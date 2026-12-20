#!/usr/bin/env node
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile, realpath, writeFile} from 'node:fs/promises';
import {dirname, extname, resolve, sep} from 'node:path';
import {setTimeout as sleep} from 'node:timers/promises';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import {connect} from './bridge.mjs';

const root = dirname(fileURLToPath(import.meta.url));
const help = `vc.mjs tabs
vc.mjs open [--id ARTICLE]
vc.mjs inspect --tab ID [--snapshot new.json]
vc.mjs fill --tab ID --id ARTICLE --author NAME --snapshot before.json --plan plan.json --receipt filled.json [--replace]
vc.mjs verify-editor|save|publish --tab ID --id ARTICLE --author NAME --topic NAME --plan plan.json --receipt filled.json
vc.mjs avatar --tab ID --profile /idNUMBER --author NAME --image FILE`;

function arg(options, key) {
  if (!options[key]) throw Error(`Missing --${key}`);
  return options[key];
}

const json = value => JSON.stringify(value);
const types = new Set(['text', 'header', 'code', 'media', 'delimiter']);
const mime = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.webp': 'image/webp', '.gif': 'image/gif'};

async function loadPlan(filename) {
  const folder = await realpath(dirname(resolve(filename)));
  const plan = JSON.parse(await readFile(filename));
  if (plan.version !== 1 || !plan.title || !Array.isArray(plan.blocks) || !plan.blocks.length) {
    throw Error('Invalid or empty editing plan');
  }
  const assets = new Map();
  for (const block of plan.blocks) {
    if (!types.has(block.type) || !block.data || typeof block.data !== 'object') throw Error('Invalid plan block');
    if (block.type === 'media') {
      const file = await realpath(resolve(folder, block.data.file));
      const type = mime[extname(file).toLowerCase()];
      if (!file.startsWith(folder + sep) || !type) throw Error('Plan assets must be image files within the plan folder');
      const bytes = await readFile(file);
      if (!bytes.length || bytes.length > 16 * 1024 * 1024) throw Error('Plan includes an empty or oversized image');
      assets.set(block, {bytes, type, name: block.data.file.split('/').pop()});
    } else if (block.type !== 'delimiter' && typeof block.data.text !== 'string') {
      throw Error('Plan block is missing text');
    }
  }
  const hash = createHash('sha256').update(json(plan));
  for (const asset of assets.values()) hash.update(createHash('sha256').update(asset.bytes).digest());
  return {plan, assets, fingerprint: hash.digest('hex')};
}

const editor = `
const root = document.querySelector('.modal-fullpage__inner') || document;
const seen = new Set(); const paragraphs = []; const editors = [];
function visit(node) {
  if (!node || typeof node !== 'object' || seen.has(node)) return;
  seen.add(node);
  if (Array.isArray(node)) { node.forEach(visit); return; }
  const c = node.component;
  if (c) {
    const name = c.type?.__name || c.type?.name;
    if (name === 'Paragraph' && c.exposed?.fill && Array.isArray(c.props.blocks)) paragraphs.push(c);
    if (name === 'Editor' && Number(c.props.id)) editors.push(c);
    visit(c.subTree);
  }
  if (Array.isArray(node.children)) visit(node.children);
  visit(node.suspense?.activeBranch);
  visit(node.ssContent);
}
visit(document.getElementById('app')?._vnode);
if (paragraphs.length !== 1 || editors.length !== 1 || !root.querySelector('.codex-editor')) {
  throw Error('Expected one saved article editor. Open its edit URL with a draft or post ID.');
}
const paragraph = paragraphs[0], id = Number(editors[0].props.id);
const blocks = () => paragraph.props.blocks;
const plain = value => {
  const el = document.createElement('div');
  el.innerHTML = value || '';
  return el.textContent.replace(/\\u200b/g, '').trim();
};
const authored = () => root.querySelector('.editor-topic-picker .author__name')?.innerText.trim();
const topic = () => root.querySelector('.editor-topic-picker__topic')?.innerText.trim();
const title = () => plain(blocks()[0]?.data?.text);
const media = () => blocks().filter(b => b.type === 'media' && b.data.items?.some(i => i.image));
const readyMedia = b => b?.data.items?.some(i => i.image?.data?.uuid);
const imageId = b => b.data.items?.find(i=>i.image)?.image?.data?.uuid;
async function signature(input) {
  const meaningful=[...input];
  while(meaningful.length>1 && meaningful.at(-1).type==='text' && !plain(meaningful.at(-1).data.text)) meaningful.pop();
  const body=meaningful.map(b=>({type:b.type,cover:b.cover,hidden:b.hidden,anchor:b.anchor,
    data:b.type==='media' ? b.data.items?.map(i=>({id:i.image?.data?.uuid,title:i.title}))
      : {text:b.data?.text,style:b.data?.style,lang:b.data?.lang,lineWrapping:b.data?.lineWrapping}
  }));
  const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(body)));
  return Array.from(new Uint8Array(digest));
}
const visible = el => el.getClientRects().length > 0;
const control = name => [...root.querySelectorAll('button')].filter(
  b => visible(b) && b.innerText.trim() === name && !b.disabled
);
const summary = () => ({
  id, title: title(), author: authored(), topic: topic(),
  autosave: root.querySelector('.editor-control-bar__autosave')?.innerText.trim(),
  code: blocks().filter(b => b.type === 'code').length,
  media: media().length,
  unconfirmedMedia: media().filter(b => !readyMedia(b)).length,
  actions: ['Сохранить', 'Опубликовать'].filter(n => control(n).length === 1),
  tools: Object.keys(paragraph.props.tools || {}),
  count: blocks().length,
});
`;

function assertTarget(state, options, plan) {
  if (state.id !== Number(arg(options, 'id'))) throw Error(`Wrong article ID: ${state.id}`);
  if (state.author !== arg(options, 'author')) throw Error(`Wrong editor author: ${state.author || 'unavailable'}`);
  if (options.topic && state.topic !== options.topic) throw Error(`Wrong topic: ${state.topic || 'unavailable'}`);
  if (plan && state.title !== plan.title) throw Error(`Wrong title: ${state.title || 'empty'}`);
}

async function run(command, options) {
  // Validate local inputs before opening a browser connection.
  const loaded = ['fill', 'verify-editor', 'save', 'publish'].includes(command) ? await loadPlan(arg(options, 'plan')) : null;
  if (options.reconnect) execFileSync('python3', [resolve(root, 'reconnect.py')], {timeout: 5000, stdio: 'inherit'});
  const client = await connect();
  try {
    const tabs = async () => (await client.call('get_windows_and_tabs')).windows.flatMap(w => w.tabs)
      .filter(tab => tab.url?.startsWith('https://vc.ru/'));
    if (command === 'tabs') {
      console.log(JSON.stringify((await tabs()).map(t => ({
        tab: t.tabId, url: t.url.split('#')[0], active: t.active,
      })), null, 2));
      return;
    }
    if (command === 'open') {
      const previous = new Set((await tabs()).map(tab => tab.tabId));
      const url = options.id ? `https://vc.ru/editor/edit/${options.id}` : 'https://vc.ru/write?modal=editor';
      await client.call('chrome_navigate', {url});
      const opened = await until(async () => {
        const candidates = (await tabs()).filter(tab => {
          if (previous.has(tab.tabId)) return false;
          const actual = new URL(tab.url);
          if (!options.id) return actual.pathname === '/write' || actual.searchParams.get('modal') === 'editor';
          return actual.pathname.replace(/\/$/, '') === `/editor/edit/${options.id}` ||
            (actual.searchParams.get('action') === 'edit' && actual.searchParams.get('id') === options.id);
        });
        if (candidates.length > 1) throw Error('More than one matching editor tab opened');
        return candidates[0];
      }, 'Editor tab did not open on the requested route');
      console.log(JSON.stringify({tab: opened.tabId, url: opened.url}));
      return;
    }
    const tabId = Number(arg(options, 'tab'));
    if (!(await tabs()).some(tab => tab.tabId === tabId)) throw Error('The chosen tab is not on vc.ru');
    const js = async code => {
      const outer = await client.call('chrome_javascript', {tabId, timeoutMs: 10000, maxOutputBytes: 1200000,
        code: `if(location.origin!=='https://vc.ru') throw Error('Wrong site');
          try { ${code} } catch (error) { return JSON.stringify({vcError: error.message}); }`});
      let response;
      try { response = JSON.parse(outer.result); } catch { throw Error('Unexpected browser response'); }
      if (response?.vcError) throw Error(response.vcError);
      return response;
    };
    const edit = code => js(editor + code);
    const state = () => edit('return JSON.stringify(summary());');
    if (command === 'avatar') {
      await changeAvatar(options, js);
      return;
    }

    async function snapshot() {
      return edit('return JSON.stringify({state:summary(),content:await signature(blocks())});');
    }

    if (command === 'inspect') {
      const before = await snapshot();
      if (options.snapshot) await writeFile(options.snapshot, json(before) + '\n', {flag: 'wx', mode: 0o600});
      console.log(JSON.stringify(before, null, 2));
      return;
    }

    const {plan, assets, fingerprint} = loaded;
    const receiptFile = arg(options, 'receipt');
    const guard = `if(id!==${Number(arg(options, 'id'))} || authored()!==${json(arg(options, 'author'))}
      || title()!==${json(plan.title)}) throw Error('Article or author changed during editing');`;
    const targetEdit = code => edit(guard + '\n' + code);
    assertTarget(await state(), options, plan);
    if (command === 'fill') {
      const baseline = JSON.parse(await readFile(arg(options, 'snapshot')));
      const before = await snapshot();
      if (json(before.content) !== json(baseline.content) || ['id', 'author', 'title', 'topic'].some(
        key => baseline.state[key] !== before.state[key])) throw Error('Editor content or settings changed since inspection');
      if (before.state.unconfirmedMedia) throw Error('Wait for existing uploads to complete');
      if (!options.replace) {
        const nonempty = await targetEdit(`return JSON.stringify(blocks().slice(1).some(
          b=>b.type!=='text'||plain(b.data.text))); `);
        if (nonempty) throw Error('Body already exists. Inspect it and pass --replace only for an authorized replacement.');
      }
      for (const type of new Set(plan.blocks.map(b => b.type))) {
        if (!before.state.tools.includes(type)) throw Error(`Editor does not recognize block type ${type}`);
      }

      // Reserve the recovery record before changing the draft.
      await writeFile(receiptFile, json({status: 'incomplete', id: before.state.id}) + '\n',
        {flag: 'wx', mode: 0o600});
      const expectedIds = [];
      try {
        for (const [index, asset] of [...assets.values()].entries()) {
          console.error(`Uploading image ${index + 1}/${assets.size}: ${asset.name}`);
          const initial = before.state.media + index;
          const data = asset.bytes.toString('base64');
          // Keep individual MCP messages small even for full-resolution covers.
          for (let offset = 0; offset < data.length; offset += 240000) {
            await targetEdit(`
              if (${offset}===0) window.__vcEditorImageParts = [];
              if (!window.__vcEditorImageParts) throw Error('Image upload buffer disappeared');
              window.__vcEditorImageParts.push(${json(data.slice(offset, offset + 240000))});
              return JSON.stringify(true);
            `);
          }
          await targetEdit(`
            if(media().length!==${initial}) throw Error('Editor media changed during upload');
            const last = () => [...root.querySelectorAll('.ce-block')].at(-1);
            const field = () => last()?.querySelector('.editor-text-tool[contenteditable=true]');
            if(!field() || plain(field().innerHTML)) root.querySelector('.codex-editor__bottom')?.click();
            await new Promise(r=>setTimeout(r,120));
            if(!field() || plain(field().innerHTML)) throw Error('Empty upload block missing');
            const encoded = window.__vcEditorImageParts?.join('');
            delete window.__vcEditorImageParts;
            if (!encoded) throw Error('Image upload buffer is empty');
            const file = new File([Uint8Array.from(atob(encoded), c=>c.charCodeAt(0))],
              ${json(asset.name)}, {type:${json(asset.type)}});
            const transfer = new DataTransfer();
            transfer.items.add(file);
            field().focus();
            field().dispatchEvent(new ClipboardEvent('paste',
              {clipboardData:transfer,bubbles:true,cancelable:true}));
            return JSON.stringify(true);
          `);
          const uuid = await until(() => targetEdit(`
            const found=media();
            if(found.length>${initial + 1}) throw Error('Unexpected upload count');
            return JSON.stringify(found.length===${initial + 1}
              ? found.at(-1).data.items.find(i=>i.image)?.image?.data?.uuid || null : null);
          `), 'Image upload not confirmed: ' + asset.name);
          expectedIds.push(uuid);
        }

        await targetEdit(`
          const planned=${json(plan.blocks)};
          const staged=${json(expectedIds)};
          const byId=new Map(media().map(b=>[imageId(b),b]));
          const original=blocks().filter(b=>b.type!=='media'||!staged.includes(imageId(b)));
          if(JSON.stringify(await signature(original))!==JSON.stringify(${json(before.content)}))
            throw Error('Original blocks changed while staging media');
          if(media().length!==${before.state.media + expectedIds.length} ||
            staged.some(uuid=>!byId.has(uuid))) throw Error('Staged images differ from the upload list');
          let nextImage=0;
          const next=planned.map(b=>{
            const base={type:b.type,cover:false,hidden:false,anchor:'',data:b.data};
            if(b.type!=='media') return base;
            const native=byId.get(staged[nextImage++]);
            const item=native.data.items.find(i=>i.image);
            return {...base,cover:!!b.data.cover,data:{title:'',items:[{...item,title:b.data.title||''}]}};
          });
          const result=[blocks()[0],...next];
          if(result.length>Number(paragraph.props.limit||1000)) throw Error('Article exceeds editor block limit');
          paragraph.exposed.fill(result);
          paragraph.emit('update:blocks', result);
          return JSON.stringify(true);
        `);
        await sleep(1000);
        await checkPlan(targetEdit, plan, expectedIds);
        await writeFile(receiptFile, json({status: 'ready', id: before.state.id, author: before.state.author,
          fingerprint, images: expectedIds}) + '\n', {mode: 0o600});
        console.log(JSON.stringify({result: 'editor verified', ...(await state())}));
        console.error('Reopen the same draft after autosave before publication. The editor can autosave image staging.');
      } catch (error) {
        console.error('Draft can contain staged images or a partial edit. Inspect it before retrying.');
        throw error;
      } finally {
        await js('delete window.__vcEditorImageParts; return JSON.stringify(true);').catch(() => {});
      }
      return;
    }

    arg(options, 'topic');
    const receipt = JSON.parse(await readFile(receiptFile));
    if (receipt.status !== 'ready' || receipt.id !== Number(options.id) ||
        receipt.author !== options.author || receipt.fingerprint !== fingerprint ||
        receipt.images?.length !== assets.size) throw Error('The fill receipt does not match this article or plan');
    await checkPlan(targetEdit, plan, receipt.images);
    if (command === 'verify-editor') {
      console.log(JSON.stringify({result: 'persisted editor matches the receipt', ...(await state())}));
      return;
    }
    if (command === 'publish') {
      const tab = (await tabs()).find(t => t.tabId === tabId);
      const url = new URL(tab.url);
      if (url.pathname !== `/editor/edit/${options.id}` &&
          !(url.searchParams.get('action') === 'edit' && url.searchParams.get('id') === options.id)) {
        throw Error('Open the exact saved draft in its own editor tab before publication');
      }
      const exists = await publicURL(options.id);
      if (exists) throw Error('Article is already public: ' + exists);
    }
    const button = command === 'publish' ? 'Опубликовать' : 'Сохранить';
    await targetEdit(`if(control(${json(button)}).length!==1) throw Error('Expected one available ${button} button');
      return JSON.stringify(true);`);
    try {
      execFileSync('/usr/bin/python3', [resolve(root, 'native.py'), 'confirm', options.id, command],
        {timeout: 12000, stdio: 'inherit'});
      const url = await until(() => publicURL(options.id), 'Public article URL has not been confirmed');
      let checked;
      for (let attempt = 0; attempt < 3; attempt++) {
        if (attempt) await sleep(attempt * 1800);
        checked = spawnSync('python3', [resolve(root, 'verify.py'), url, '--plan', options.plan, '--topic', options.topic],
          {timeout: 90000, encoding: 'utf8'});
        if (checked.status === 0) break;
      }
      if (checked.status !== 0) {
        throw Error(checked.stderr?.trim() || checked.error?.message || 'public verification failed');
      }
      process.stdout.write(checked.stdout);
      console.log(url);
    } catch (error) {
      throw Error(`Submission or persistence is unconfirmed for article ${options.id}. Check the same public URL and draft before any retry. ${error.message}`);
    }
  } finally {
    client.close();
  }
}

async function until(read, message, attempts = 18) {
  for (let i = 0; i < attempts; i++) {
    const value = await read();
    if (value) return value;
    await sleep(650);
  }
  throw Error(message);
}

async function checkPlan(edit, plan, ids) {
  const result = await edit(`
    const planned=${json(plan.blocks)}, ids=${json(ids)};
    const expected=(value)=>value.trim().replace(/^<p>|<\\/p>$/g,'');
    const actual=blocks().slice(1);
    while(actual.at(-1)?.type==='text'&&!plain(actual.at(-1).data.text)) actual.pop();
    if(actual.length!==planned.length) throw Error('Expected '+planned.length+' body blocks, found '+actual.length);
    let mediaIndex=0;
    for(const [i,want] of planned.entries()){
      const got=actual[i];
      if(got.type!==want.type) throw Error('Block '+(i+1)+': expected '+want.type+', found '+got.type);
      if(want.type==='code'&&(got.data.text!==want.data.text||got.data.lang!==want.data.lang||
          Boolean(got.data.lineWrapping)!==want.data.lineWrapping)) throw Error('Code differs in block '+(i+1));
      if((want.type==='header'||want.type==='text')&&expected(got.data.text)!==expected(want.data.text))
        throw Error('Text or links differ in block '+(i+1));
      if(want.type==='header'&&got.data.style!==want.data.style) throw Error('Heading level differs in block '+(i+1));
      if(want.type==='media'){
        const item=got.data.items?.find(i=>i.image);
        if(!item?.image?.data?.uuid||(ids&&item.image.data.uuid!==ids[mediaIndex]) ||
            (item.title||'')!==(want.data.title||'')||!!got.cover!==!!want.data.cover)
          throw Error('Image, cover, or caption differs in block '+(i+1));
        mediaIndex++;
      }
    }
    root.querySelectorAll('.ce-block img').forEach(i=>i.loading='eager');
    return JSON.stringify({expected:mediaIndex});
  `);
  await until(() => edit(`
    const nodes=[...root.querySelectorAll('.ce-block img')].filter(visible);
    return JSON.stringify(nodes.length>=${result.expected} && nodes.every(i=>i.complete&&i.naturalWidth>0));
  `), 'One or more editor images did not load');
}

async function publicURL(id) {
  const response = await fetch(`https://vc.ru/${id}`, {signal: AbortSignal.timeout(10000),
    headers: {'Cache-Control': 'no-cache', 'User-Agent': 'Mozilla/5.0'}});
  if (response.status === 404 || response.status === 410) return null;
  const url = new URL(response.url);
  if (!response.ok || url.origin !== 'https://vc.ru') throw Error(`Public check returned HTTP ${response.status}`);
  const html = await response.text();
  if (!new RegExp(`/(?:[^/]+/)?${id}(?:-|/|$)`).test(url.pathname) || !html.includes('content__blocks')) {
    throw Error('Public result is neither the requested article nor a definitive 404');
  }
  return url.origin + url.pathname;
}

async function changeAvatar(options, js) {
  const profile = arg(options, 'profile');
  if (!/^\/id\d+$/.test(profile)) throw Error('Expected profile path /idNUMBER');
  const file = await realpath(arg(options, 'image'));
  execFileSync('python3', [resolve(root, 'verify.py'), '--validate-image', file], {stdio: 'inherit'});
  const author = arg(options, 'author');
  await js(`
    if(location.pathname!==${json(profile)}) throw Error('Wrong profile');
    const card=document.querySelector('.subsite-card');
    if(card?.querySelector('h1')?.innerText.trim()!==${json(author)} ||
       ![...card.querySelectorAll('button')].some(b=>b.innerText.trim()==='Редактировать'))
      throw Error('Owner controls are unavailable on the requested profile');
    const overlay=card.querySelector('.subsite-card__avatar .subsite-avatar__overlay');
    if(!overlay) throw Error('Avatar edit control unavailable');
    overlay.click();
    return JSON.stringify(true);
  `);
  await js(`
    if(location.pathname!==${json(profile)}) throw Error('Profile changed');
    const choices=[...document.querySelectorAll('.context-list-option')].filter(
      n=>n.getClientRects().length&&n.innerText.trim()==='Изменить');
    if(choices.length!==1) throw Error('Expected one avatar menu with Изменить');
    choices[0].click();
    return JSON.stringify(true);
  `);
  execFileSync('/usr/bin/python3', [resolve(root, 'native.py'), 'avatar', profile, file],
    {stdio: 'inherit', timeout: 12000});
  await until(async () => {
    try {
      execFileSync('python3', [resolve(root, 'verify.py'), `https://vc.ru${profile}`, '--avatar', file],
        {timeout: 18000, stdio: 'pipe'});
      return true;
    } catch { return false; }
  }, 'Public avatar does not match the supplied image. Check the existing profile before retrying.', 8);
  console.log(`Public avatar verified: https://vc.ru${profile}`);
}

try {
  const [command, ...args] = process.argv.slice(2);
  if (!command || command === '--help') console.log(help);
  else {
    const options = Object.fromEntries(['tab', 'id', 'author', 'snapshot', 'plan', 'topic', 'profile', 'image', 'receipt']
      .map(key => [key, {type: 'string'}]));
    options.replace = {type: 'boolean'};
    options.reconnect = {type: 'boolean'};
    const {values} = parseArgs({args, options});
    if (!['tabs', 'open', 'inspect', 'fill', 'verify-editor', 'save', 'publish', 'avatar'].includes(command)) throw Error(help);
    if (values.id && !/^\d+$/.test(values.id)) throw Error('Invalid article ID');
    await run(command, values);
  }
} catch (error) {
  console.error('ERROR: ' + error.message);
  process.exitCode = 1;
}
