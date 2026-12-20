import {execFileSync, spawn} from 'node:child_process';
import {existsSync, readdirSync} from 'node:fs';
import {homedir} from 'node:os';
import {join} from 'node:path';
import {createInterface} from 'node:readline';

function bridgePath() {
  if (process.env.VC_CHROME_BRIDGE) return process.env.VC_CHROME_BRIDGE;
  const roots = [];
  try {
    roots.push(execFileSync('npm', ['root', '-g'], {encoding: 'utf8', timeout: 5000}).trim());
  } catch {}
  const nvm = join(process.env.NVM_DIR || join(homedir(), '.nvm'), 'versions', 'node');
  if (existsSync(nvm)) {
    for (const version of readdirSync(nvm).sort().reverse()) {
      roots.push(join(nvm, version, 'lib', 'node_modules'));
    }
  }
  const bridge = roots.map(root => join(root, 'mcp-chrome-bridge', 'dist', 'mcp', 'mcp-server-stdio.js'))
    .find(existsSync);
  if (!bridge) throw Error('mcp-chrome-bridge is missing. Set VC_CHROME_BRIDGE to its stdio entry point.');
  return bridge;
}

export async function connect() {
  const processHandle = spawn(process.env.VC_NODE || process.execPath, [bridgePath()],
    {stdio: ['pipe', 'pipe', 'ignore']});
  const pending = new Map();
  let id = 0;

  function rejectAll(error) {
    for (const waiter of pending.values()) waiter.reject(error);
  }

  processHandle.on('error', rejectAll);
  processHandle.stdin.on('error', rejectAll);
  processHandle.on('exit', () => rejectAll(Error('Chrome bridge stopped before responding')));
  createInterface({input: processHandle.stdout}).on('line', line => {
    let message;
    try { message = JSON.parse(line); } catch { return; }
    const waiter = pending.get(message.id);
    if (!waiter) return;
    if (message.error) waiter.reject(Error(message.error.message));
    else waiter.resolve(message.result);
  });

  const write = message => processHandle.stdin.write(JSON.stringify({jsonrpc: '2.0', ...message}) + '\n');

  function request(method, params = {}) {
    const requestId = ++id;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        pending.delete(requestId);
        reject(Error('Chrome bridge timed out: ' + method));
      }, 25000);
      const cleanup = callback => value => {
        clearTimeout(timer);
        pending.delete(requestId);
        callback(value);
      };
      pending.set(requestId, {resolve: cleanup(resolve), reject: cleanup(reject)});
      write({id: requestId, method, params});
    });
  }

  try {
    await request('initialize', {
      protocolVersion: '2024-11-05', capabilities: {}, clientInfo: {name: 'vc-editor', version: '1'},
    });
    write({method: 'notifications/initialized'});
  } catch (error) {
    processHandle.kill();
    throw error;
  }
  return {
    async call(name, arguments_ = {}) {
      const result = await request('tools/call', {name, arguments: arguments_});
      const payload = result?.content?.find(item => item.type === 'text')?.text;
      if (!payload || result.isError) throw Error(`Chrome tool ${name} failed: ${payload?.slice(0, 220) || 'no result'}`);
      let data;
      try { data = JSON.parse(payload); } catch { throw Error(`Chrome tool ${name} returned an invalid response`); }
      if (data.success === false || data.redacted) {
        throw Error(`Chrome tool ${name} rejected the operation: ${String(data.error || data.message || 'redacted response').slice(0, 220)}`);
      }
      return data;
    },
    close: () => processHandle.kill(),
  };
}
