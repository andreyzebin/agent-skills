#include <fcntl.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static void checked(int result) {
    if (result < 0) {
        perror("virtual keyboard");
        exit(1);
    }
}

static void key(int fd, int code, int value) {
    struct input_event event = {.type = EV_KEY, .code = code, .value = value};
    struct input_event sync = {.type = EV_SYN, .code = SYN_REPORT};
    checked(write(fd, &event, sizeof(event)));
    checked(write(fd, &sync, sizeof(sync)));
}

static void chord(int fd, int modifier, int code) {
    key(fd, modifier, 1);
    key(fd, code, 1);
    key(fd, code, 0);
    key(fd, modifier, 0);
}

int main(void) {
    int fd = open("/dev/uinput", O_WRONLY);
    checked(fd);
    checked(ioctl(fd, UI_SET_EVBIT, EV_KEY));
    for (int code = KEY_ESC; code <= KEY_CAPSLOCK; code++) {
        checked(ioctl(fd, UI_SET_KEYBIT, code));
    }
    checked(ioctl(fd, UI_SET_KEYBIT, KEY_INSERT));
    struct uinput_setup setup = {.id = {.bustype = BUS_VIRTUAL, .vendor = 1, .product = 1}, .name = "Temporary article editor keyboard"};
    checked(ioctl(fd, UI_DEV_SETUP, &setup));
    checked(ioctl(fd, UI_DEV_CREATE));
    usleep(650000);
    puts("ready");
    fflush(stdout);
    char command;
    while (read(STDIN_FILENO, &command, 1) == 1) {
        if (command == 'a') chord(fd, KEY_LEFTCTRL, KEY_A);
        if (command == 'p') chord(fd, KEY_LEFTSHIFT, KEY_INSERT);
        usleep(120000);
    }
    checked(ioctl(fd, UI_DEV_DESTROY));
    close(fd);
}
