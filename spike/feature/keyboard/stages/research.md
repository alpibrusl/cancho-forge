# RESEARCH: "A USB keyboard plugged into the machine types at cancho-os's console."

Written 2026-12-04. Answers part 5 of `map.md`, by number. Every fact was read from a fetched copy of
the source named, unless marked "(from memory, not fetched)". Nothing was run.

Short names: **HID** = HID class definition 1.11, https://www.usb.org/sites/default/files/hid1_11.pdf ·
**HUT** = HID Usage Tables 1.5, ch. 10, https://www.usb.org/sites/default/files/hut1_5.pdf ·
**USB2** = USB 2.0 (April 27, 2000), https://www.usb.org/document-library/usb-20-specification (text read from
https://www.pjrc.com/teensy/beta/usb20.pdf) · **xHCI** = xHCI **Revision 1.2, May 2019** (1.2c could not be fetched),
https://web.archive.org/web/2023id_/https://www.intel.com/content/dam/www/public/us/en/documents/technical-specifications/extensible-host-controler-interface-usb-xhci.pdf ·
**QEMU** = tag v8.2.2, https://github.com/qemu/qemu/tree/v8.2.2 · **Linux** = tag v6.6 (GPL-2.0),
https://github.com/torvalds/linux/tree/v6.6 · **FreeBSD** = https://github.com/freebsd/freebsd-src (main) ·
**OpenBSD** = https://github.com/openbsd/src (master) · **TinyUSB** = https://github.com/hathach/tinyusb (master, MIT) ·
**Adafruit** = https://github.com/adafruit/Adafruit_CircuitPython_HID (MIT) · **kbd** = https://github.com/legionus/kbd
(`data/keymaps/i386/qwerty/es.map`).

## 1. The boot keyboard input report

Length: 8 bytes. A device may append more, but the first 8 must have this form and "The report may not
exceed 8 bytes in length" (HID Appendix B). Source: HID Appendix B.1; modifier bits HID 8.3.

| byte | content |
|---|---|
| 0 | modifier bits (table below) |
| 1 | reserved, a constant "for OEM use"; the host must disregard it (HID B.1 note, F.4) |
| 2..7 | six key numbers, each a usage of page 0x07; 0x00 = empty slot. Order has no meaning (HID Appendix C) |

| bit of byte 0 | mask | key | usage |
|---|---|---|---|
| 0 | 0x01 | Left Ctrl | 0xE0 |
| 1 | 0x02 | Left Shift | 0xE1 |
| 2 | 0x04 | Left Alt | 0xE2 |
| 3 | 0x08 | Left GUI | 0xE3 |
| 4 | 0x10 | Right Ctrl | 0xE4 |
| 5 | 0x20 | Right Shift | 0xE5 |
| 6 | 0x40 | Right Alt (AltGr) | 0xE6 |
| 7 | 0x80 | Right GUI | 0xE7 |

| key array value | name | meaning |
|---|---|---|
| 0x00 | Reserved (no event) | slot empty |
| 0x01 | Keyboard ErrorRollOver | too many keys, or a combination the device cannot resolve; sent in **all six** slots, modifiers still valid (HID Appendix C, F.3) |
| 0x02 | Keyboard POSTFail | status, "Not a physical key" (HUT ch. 10 footnote 1) |
| 0x03 | Keyboard ErrorUndefined | same footnote |

In boot protocol the byte in the array equals the usage number itself (HID Appendix C last bullet, F.5:
"the Usage is equal to the Logical Index"). Example in HID F.5: `00 00 04 3A 5D 00 00 00` = A, F1, keypad 5.

## 2. What marks a boot keyboard

| field | offset in interface descriptor | value | source |
|---|---|---|---|
| bInterfaceClass | 5 | 0x03 (HID) | HID E.3 |
| bInterfaceSubClass | 6 | 0x01 (Boot Interface) ; 0 = none, 2..255 reserved | HID 4.2 |
| bInterfaceProtocol | 7 | 0x01 (Keyboard) ; 2 = Mouse, 0 = none; meaningful only when the subclass is 1 | HID 4.3 |

The class is at the interface, not the device: the device descriptor's bDeviceClass is 0 (USB2 Table 9-8;
QEMU's is 0). Yes, it can be used from those three alone: the boot subclass exists because the report
descriptor's parser "represents a significant amount of code" (HID 4.2), "the BIOS does not actually read
the Report descriptors" (HID Appendix B), and the steps of HID F.5 are: choose a configuration with such an
interface, send Set_Protocol(boot), read 8-byte reports. The report descriptor of a boot keyboard
describes its *other* protocol and need not match the boot report (HID F.3). Linux `usbkbd.c` matches on
exactly these three values (`usb_kbd_id_table`) and requires `bNumEndpoints == 1` and an interrupt IN endpoint.

## 3. Class requests

Setup bytes (HID 7.2, 7.2.1 to 7.2.6). wIndex = the interface number in every one.

| request | bmRequestType | bRequest | wValue | wIndex | wLength | data |
|---|---|---|---|---|---|---|
| GET_REPORT | 0xA1 | 0x01 | type<<8 \| report ID (type 1 input, 2 output, 3 feature; ID 0) so 0x0100 for the input report | iface | 8 | the report |
| GET_IDLE | 0xA1 | 0x02 | report ID | iface | 1 | idle rate |
| GET_PROTOCOL | 0xA1 | 0x03 | 0 | iface | 1 | 0 boot, 1 report |
| SET_REPORT (LEDs) | 0x21 | 0x09 | 0x0200 (output, ID 0) | iface | 1 | one byte, see 11 |
| SET_IDLE | 0x21 | 0x0A | duration<<8 \| report ID; duration in 4 ms units, 0 = indefinite | iface | 0 | none |
| SET_PROTOCOL | 0x21 | 0x0B | 0 = boot, 1 = report | iface | 0 | none |

Required of a boot keyboard (HID Appendix G): Get_Report required, Set_Report optional (but required when
an output report is declared, footnote 1), Get_Idle required, Set_Idle required, Get_Protocol required,
Set_Protocol required. Protocol after reset: **report protocol** ("When initialized, all devices default to
report protocol. However the host should not make any assumptions about the device's state and should set
the desired protocol whenever initializing a device", HID 7.2.6; "shall, upon reset, return to the non-boot
protocol", F.3). The host "shall issue a Set_Protocol request to the keyboard after configuring" it (F.4).
The report descriptor is fetched with GET_DESCRIPTOR sent to the interface: 0x81, 0x06, wValue 0x2200,
wIndex iface, wLength = wDescriptorLength (HID 7.1.1); a boot-only host does not need it.

What reference drivers send: U-Boot `common/usb_kbd.c:557-565`: Set_Protocol(0), then Set_Idle. FreeBSD
`ukbd.c:1343-1359`: Set_Protocol(0) only when the quirk `UQ_KBD_BOOTPROTO` is set or the report descriptor
gave no usable key (otherwise it stays in report protocol), then Set_Idle(0), failure ignored. Linux
`usbkbd.c` v6.6 sends **neither** Set_Protocol nor Set_Idle (no such call in the file); Linux `usbhid`
sends Set_Idle(0) (`hid-core.c:1036`).

## 4. Descriptor layouts and how they are walked

All multi-byte fields little-endian. Types (USB2 Table 9-5; HID 7.1): DEVICE 1, CONFIGURATION 2, STRING 3,
INTERFACE 4, ENDPOINT 5, DEVICE_QUALIFIER 6, OTHER_SPEED_CONFIGURATION 7, HID 0x21, REPORT 0x22, PHYSICAL 0x23.

Device, 18 bytes (USB2 Table 9-8): 0 bLength 0x12; 1 type 1; 2..3 bcdUSB; 4, 5, 6 bDeviceClass,
bDeviceSubClass, bDeviceProtocol (0 = class is per interface); **7 bMaxPacketSize0** (only 8, 16, 32, 64);
8..9 idVendor; 10..11 idProduct; 12..13 bcdDevice; 14, 15, 16 iManufacturer, iProduct, iSerialNumber;
**17 bNumConfigurations**.

Configuration, 9 bytes (Table 9-10): 0 bLength 9; 1 type 2; **2..3 wTotalLength**; 4 bNumInterfaces;
**5 bConfigurationValue** (the argument of SET_CONFIGURATION); 6 iConfiguration; 7 bmAttributes (bit 7
always 1, bit 6 self-powered, bit 5 remote wakeup); 8 bMaxPower in 2 mA units.

Interface, 9 bytes (Table 9-12): 0 bLength 9; 1 type 4; **2 bInterfaceNumber**; 3 bAlternateSetting;
**4 bNumEndpoints**; **5 bInterfaceClass**; **6 bInterfaceSubClass**; **7 bInterfaceProtocol**; 8 iInterface.

HID descriptor, 9 bytes with one class descriptor (HID 6.2.1): 0 bLength; 1 type 0x21; 2..3 bcdHID;
4 bCountryCode (0 = not supported, 25 = Spanish, 33 = US: "may" be set, usually 0); 5 bNumDescriptors (>= 1);
6 bDescriptorType 0x22; 7..8 wDescriptorLength (the report descriptor's size); then 3 more bytes per extra
descriptor (type at 9, length at 10..11, ...), so bLength = 6 + 3*bNumDescriptors.

Endpoint, 7 bytes (Table 9-13): 0 bLength 7; 1 type 5; **2 bEndpointAddress** (bits 3..0 number, bit 7
1 = IN); **3 bmAttributes** (bits 1..0: 0 control, 1 isochronous, 2 bulk, 3 interrupt); **4..5
wMaxPacketSize** (bits 10..0 size; bits 12..11 extra transactions per microframe, high speed only);
**6 bInterval**.

The fields a driver must read are the ones in bold.
Order inside GET_DESCRIPTOR(CONFIGURATION): configuration, then per interface: interface, HID, endpoint(s);
"The HID descriptor shall be interleaved between the Interface and Endpoint descriptors" (HID 7.1, F.3).
The report descriptor and strings are never in it. An optional second endpoint (interrupt OUT) may follow
(HID 4.4).

Walking (USB2 9.5): every descriptor starts with bLength then bDescriptorType; the next one is at
`offset + bLength`. A bLength smaller than the defined size makes the descriptor invalid and "should be
rejected by the host"; a larger one is legal, the extra bytes are skipped, and "the next descriptor is
located using the length returned rather than the length expected". Unknown types (class, vendor,
interface association 0x0B, SuperSpeed endpoint companion 0x30) are skipped the same way. bLength 0 or 1
is not given a rule beyond "invalid": a walker must stop on bLength < 2 or it does not advance (inference
from 9.5, not a quoted rule).

Largest wTotalLength: the field is 16 bits, so 65,535 is the only limit the specification gives (Table
9-10). QEMU builds every configuration in a buffer of `USB_DESC_MAX_LEN` 8192 (`hw/usb/desc.h`). QEMU's
keyboard is 34 bytes. Usual practice (USB2 9.4.3 allows a shorter wLength, "only the initial bytes ... are
returned"): ask for 9 bytes, read wTotalLength, ask again for that many. A typical largest size for real
keyboards: not found in a source.

## 5. Standard requests before reports flow

Setup packet, 8 bytes (USB2 Table 9-2): bmRequestType, bRequest, wValue(2), wIndex(2), wLength(2).

| step | bmRequestType | bRequest | wValue | wIndex | wLength | source |
|---|---|---|---|---|---|---|
| GET_DESCRIPTOR(device), first 8 bytes | 0x80 | 6 | 0x0100 | 0 | 8 | USB2 9.4.3; xHCI 4.3.4 note |
| GET_DESCRIPTOR(device), whole | 0x80 | 6 | 0x0100 | 0 | 18 | USB2 9.4.3 |
| SET_ADDRESS | 0x00 | 5 | address 1..127 | 0 | 0 | USB2 9.4.6 |
| GET_DESCRIPTOR(configuration i) | 0x80 | 6 | 0x0200 \| i | 0 | 9, then wTotalLength | USB2 9.4.3 |
| SET_CONFIGURATION | 0x00 | 9 | bConfigurationValue (low byte) | 0 | 0 | USB2 9.4.7 |
| then class: SET_PROTOCOL(0), SET_IDLE | see 3 | | | | | HID F.4, F.5 |

As bytes: GET_DESCRIPTOR(device, 18) = `80 06 00 01 00 00 12 00`; SET_CONFIGURATION(1) = `00 09 01 00 00 00 00 00`;
SET_PROTOCOL(boot, iface 0) = `21 0B 00 00 00 00 00 00`; SET_IDLE(0) = `21 0A 00 00 00 00 00 00`.

What xHCI does itself: **SET_ADDRESS only**. Address Device with BSR = 0 makes the controller choose the
address and send SET_ADDRESS (xHCI 4.3.4, 4.6.5 note); with BSR = 1 it does not. Software must never put
SET_ADDRESS on the control ring: the controller "shall generate a TRB Error" (4.6.5 note). Everything else
is software's: the first GET_DESCRIPTOR of 8 bytes to learn bMaxPacketSize0 and then update the control
endpoint's Max Packet Size (4.6.5; Evaluate Context), SET_CONFIGURATION as a control transfer **and** a
Configure Endpoint command with the matching endpoint context; reports may be queued only after both
succeed (xHCI 4.3.5). QEMU's xhci does the same (`hcd-xhci.c:2165-2178`: on BSR = 0 it sends SET_ADDRESS itself).

## 6. Usage numbers (page 0x07) and which depend on layout

Source: HUT chapter 10. Footnote 2 ("Typically remapped for other languages in the host system") marks the
layout-dependent ones: the letters a c m o p q w x y z (0x04 0x06 0x10 0x12 0x13 0x14 0x1A 0x1B 0x1C 0x1D),
all digits 0x1E..0x27, and the punctuation 0x2D 0x2E 0x2F 0x30 0x33 0x34 0x35 0x36 0x37 0x38; 0x32 and 0x64
carry per-country footnotes (5 and 9). The usage names a **position** (the US legend), not a character:
a German keyboard sends the Y usage for its Z key (HUT ch. 10 note). Not layout-dependent: everything in
the second table.

| usage | key | | usage | key |
|---|---|---|---|---|
| 0x04..0x1D | a..z (0x04 + letter index) | | 0x33 | ; : |
| 0x1E..0x26 | 1..9 | | 0x34 | ' " |
| 0x27 | 0 | | 0x35 | ` ~ |
| 0x2D | - _ | | 0x36 | , < |
| 0x2E | = + | | 0x37 | . > |
| 0x2F | [ { | | 0x38 | / ? |
| 0x30 | ] } | | 0x32 | Non-US # ~ (ISO key beside Enter) |
| 0x31 | \ \| | | 0x64 | Non-US \ \| (ISO key beside Left Shift) |

| usage | key | | usage | key |
|---|---|---|---|---|
| 0x28 | Return (Enter) | | 0x4F | Right Arrow |
| 0x29 | Escape | | 0x50 | Left Arrow |
| 0x2A | Backspace ("DELETE (Backspace)") | | 0x51 | Down Arrow |
| 0x2B | Tab | | 0x52 | Up Arrow |
| 0x2C | Space | | 0x53 | Keypad Num Lock |
| 0x39 | Caps Lock (non-locking: sent while held) | | 0x54 0x55 0x56 0x57 | Keypad / * - + |
| 0x3A..0x45 | F1..F12 | | 0x58 | Keypad Enter |
| 0x46 0x47 0x48 | PrintScreen, Scroll Lock, Pause | | 0x59..0x61 | Keypad 1..9 (End, Down, PgDn, Left, 5, Right, Home, Up, PgUp) |
| 0x49 0x4A 0x4B | Insert, Home, PageUp | | 0x62 | Keypad 0 / Insert |
| 0x4C | Delete Forward | | 0x63 | Keypad . / Delete |
| 0x4D 0x4E | End, PageDown | | 0x65 | Application (menu) |
| 0xE0..0xE7 | modifiers; never in the array of a boot report (HID 8.3) | | 0x87..0x8B | International1..5 |

A boot keyboard must support all usages of an 84-key keyboard (HID F.3; HUT "Boot" column). Keypad Enter
and Return are different usages (HUT footnote 3). The arrows and the Insert..PageDown block do not change
with Ctrl/Alt/Shift/NumLock (footnote 7).

## 7. Usage + Shift to ASCII

### US

Source: Adafruit `keyboard_layout_us.py` `ASCII_TO_KEYCODE` (MIT; all 128 codes, inverted here by script),
agreeing with TinyUSB `HID_KEYCODE_TO_ASCII` (MIT) and OpenBSD `ukbdmap.c` `ukbd_keydesc_us` (indexed by
usage) for every row below. Letters: usage 0x04+n gives 0x61+n ('a'+n), with Shift 0x41+n. Caps Lock
affects letters only (Linux `keyboard.c` treats letter keysyms as the caps-lockable type; from memory, not
fetched in detail).

| usage | plain | shifted | | usage | plain | shifted |
|---|---|---|---|---|---|---|
| 0x1E | 1 0x31 | ! 0x21 | | 0x2D | - 0x2D | _ 0x5F |
| 0x1F | 2 0x32 | @ 0x40 | | 0x2E | = 0x3D | + 0x2B |
| 0x20 | 3 0x33 | # 0x23 | | 0x2F | [ 0x5B | { 0x7B |
| 0x21 | 4 0x34 | $ 0x24 | | 0x30 | ] 0x5D | } 0x7D |
| 0x22 | 5 0x35 | % 0x25 | | 0x31 | \ 0x5C | \| 0x7C |
| 0x23 | 6 0x36 | ^ 0x5E | | 0x33 | ; 0x3B | : 0x3A |
| 0x24 | 7 0x37 | & 0x26 | | 0x34 | ' 0x27 | " 0x22 |
| 0x25 | 8 0x38 | * 0x2A | | 0x35 | ` 0x60 | ~ 0x7E |
| 0x26 | 9 0x39 | ( 0x28 | | 0x36 | , 0x2C | < 0x3C |
| 0x27 | 0 0x30 | ) 0x29 | | 0x37 | . 0x2E | > 0x3E |
| 0x2C | space 0x20 | space | | 0x38 | / 0x2F | ? 0x3F |

That is all 95 printable codes 32..126 (26+26 letters, 21 keys x 2, space). The three sources differ on
non-printing keys: Enter 0x28 is 0x0A in Adafruit, 0x0D in TinyUSB; Backspace 0x2A is 0x08 in both; Delete
Forward 0x4C is 0x7F in Adafruit; Tab 0x09; Escape 0x1B. Keypad (TinyUSB): 0x54 '/', 0x55 '*', 0x56 '-',
0x57 '+', 0x58 '\r', 0x59..0x61 '1'..'9', 0x62 '0', 0x63 '.' (digits only with NumLock; TinyUSB gives them
unshifted, 0 shifted). On a US table 0x32 = `\ |` in OpenBSD, `# ~` in TinyUSB; 0x64 is `\ |` (HUT fn. 9: UK).

### Spanish (ISO)

Sources: OpenBSD `ukbdmap.c` `ukbd_keydesc_es` (indexed by usage; it overrides the US table) and kbd
`es.map` (Linux keycodes, turned into usages with the table `usb_kbd_keycode` of Linux `usbkbd.c`). Rows
not listed are as US (letters, 5 %, space). AltGr = Right Alt, modifier bit 6 (OpenBSD `KC(230)` =
`Mode_switch`). (o) = OpenBSD only, (k) = es.map only.

| usage | plain | shifted | AltGr | | usage | plain | shifted | AltGr |
|---|---|---|---|---|---|---|---|---|
| 0x1E | 1 | ! | \| | | 0x2E | ¡ | ¿ | ~ (k) |
| 0x1F | 2 | " | @ | | 0x2F | dead grave | dead circumflex | [ |
| 0x20 | 3 | · | # | | 0x30 | + | * | ] |
| 0x21 | 4 | $ | ~ | | 0x31, 0x32 | ç | Ç | } |
| 0x23 | 6 | & | ¬ (k) | | 0x33 | ñ | Ñ | |
| 0x24 | 7 | / | { (k) | | 0x34 | dead acute | dead diaeresis | { |
| 0x25 | 8 | ( | [ (k) | | 0x35 | º | ª | \ |
| 0x26 | 9 | ) | ] (k) | | 0x36 | , | ; | |
| 0x27 | 0 | = | } (k) | | 0x37 | . | : | |
| 0x2D | ' | ? | \ (k) | | 0x38 | - | _ | |
| | | | | | 0x64 | < | > | |

ASCII reachable only with AltGr: `| @ # ~ [ ] { } \`. ASCII reachable only through a dead key:
`` ` `` (dead grave then space) and `^` (dead circumflex then space). Not ASCII, so dropped by a shell that
keeps 32..126: ñ Ñ ç Ç ¡ ¿ º ª · ¬ and every accented vowel. The AltGr column of 7 8 9 0 and ' is es.map's
own addition ("as per IBM/AIX"), not printed on Spanish ISO keycaps; AltGr+E = € is in neither source.

Dead keys, as Linux defines them (`drivers/tty/vt/keyboard.c`, `handle_diacr`): the dead key types nothing
and is remembered; at the next key, if the pair (accent, base) is in the accent table the combined
character is typed; if the next key is space or the same dead key, the accent character itself is typed;
otherwise the accent character and then the key are both typed.

## 8. What a serial terminal sends

| key | bytes | source |
|---|---|---|
| Enter | 0x0D (CR). The shell also takes 0x0A | Linux `keyboard.c` `fn_enter`: `'\r'`, plus `'\n'` only in CRLF mode |
| Backspace | 0x7F (DEL) on the Linux console and most terminals; Ctrl+Backspace = 0x08 | Linux `defkeymap.map`: `keycode 14 = Delete`, `control keycode 14 = BackSpace` |
| Tab | 0x09 | `defkeymap.map` keycode 15; ASCII |
| Escape | 0x1B | `defkeymap.map` keycode 1 |
| Ctrl+letter | letter & 0x1F: Ctrl-A 0x01 .. Ctrl-Z 0x1A; Ctrl-C 0x03, Ctrl-D 0x04; Ctrl-@/Ctrl-Space 0x00, Ctrl-[ 0x1B, Ctrl-\ 0x1C, Ctrl-] 0x1D | ASCII convention (from memory, not fetched); `control keycode 57 = nul` and `control keycode 3 = nul` are in `defkeymap.map` |
| Up, Down, Right, Left | ESC [ A, ESC [ B, ESC [ C, ESC [ D (`1B 5B 41..44`); ESC O A..D in application-cursor mode | Linux `keyboard.c` `k_cur` (`"BDCA"` for down, left, right, up) and `applkey` |
| Home, Insert, Delete, End, PgUp, PgDn | ESC [ 1 ~, 2 ~, 3 ~, 4 ~, 5 ~, 6 ~ (Linux console); xterm sends ESC [ H / ESC [ F for Home/End (from memory) | `defkeymap.map` strings Find, Insert, Remove, Select, Prior, Next |

The shell today drops every byte of an escape sequence's ESC and keeps the printable rest (map.md part 1),
so an arrow sent as `ESC [ A` would type `[A`.

## 9. Repeat

The report is state, not events: "Reports must contain a list of keys currently pressed and not make/break
codes" (HID Appendix C). Repeat is the host's work: "'Repeat Rate' and 'Delay Before First Repeat' are
implemented by the host and not in the keyboard"; the host may count reports, use its own clock, or use
the idle rate (HID Appendix C, F.4).

Set_Idle (HID 7.2.4): the endpoint NAKs polls while the report is unchanged. Upper byte of wValue 0 =
indefinitely (a report only on change); n != 0 = repeat the unchanged report every n * 4 ms (4 ms to 1.020 s,
accuracy +/-(10% + 2 ms)); lower byte = report ID, 0 = all. "The recommended default idle rate ... is 500
milliseconds for keyboards". A boot keyboard without Set_Idle sends a report at every poll (F.3).

| system | delay before first repeat | then | source |
|---|---|---|---|
| Linux input core | 250 ms | every 33 ms (about 30/s) | `drivers/input/input.c` `input_enable_softrepeat(dev, 250, 33)` |
| FreeBSD ukbd | 250 ms minimum (`kb_delay1`) | 34 ms minimum (`kb_delay2`) | `ukbd.c:2013-2014` |
| U-Boot | 400 ms (10 x 40) | every 40 ms (25/s); it sets Set_Idle to 40/4 = 10 so the device re-sends | `common/usb_kbd.c:53-54, 562` (GPL-2.0+) |
| PC BIOS / Windows default | 500 ms, about 10.9/s (BIOS); 250 ms..1 s, 2..30/s (Windows) | | (from memory, not fetched) |

## 10. From two reports to press and release

HID Appendix C and F.4/F.5: order inside a report means nothing; compare the previous report with the new
one. Common to Linux `usbkbd.c` `usb_kbd_irq`, OpenBSD `hidkbd.c` `hidkbd_decode`, FreeBSD `ukbd.c`:

1. Modifiers: for each of the 8 bits of byte 0, a change is a press or release of usage 0xE0 + bit.
2. Releases: every value of old[2..7] that is > 3 (Linux) / != 0 (OpenBSD) and absent from new[2..7].
3. Presses: every value of new[2..7] that is > 3 and absent from old[2..7].
4. Keep the new report as old. Several events may come in one report; their order is undefined (HID App. C).

Rollover: when more than six keys are down, or the device cannot resolve the combination, all six slots
hold 0x01 and the modifier byte is still valid (HID Appendix C table: "Phantom state ... Modifiers still
reported"). What readers do with it:

| reader | on a report whose array holds 0x01 |
|---|---|
| OpenBSD `hidkbd.c:500-503` | `keycode[0] == KEY_ERROR`: the whole report is ignored, old state kept |
| FreeBSD `ukbd.c:863-866` | the new state is replaced by the old one, report ignored |
| NetBSD `ukbd.c:815` | ignored when KEY_ERROR is set |
| Linux generic HID `drivers/hid/hid-core.c:1583-1590` | "Ignore report if ErrorRollOver": the array field is skipped |
| Linux `usbkbd.c` | **no rollover test**: 0x01 fails the `> 3` test, so every held key is reported released, and pressed again when a normal report returns |

The first four agree: ignore the array of a rollover report and keep the previous keys. Whether the
modifier byte of such a report should still be applied: the specification says it is valid; OpenBSD and
FreeBSD drop it with the rest. OpenBSD also delays decoding 20 ms for keyboards that "generate a key up
followed by a key down for the same key after about 10 ms" (`hidkbd.c:445-453`).

## 11. LEDs

Output report, 1 byte (HID Appendix B.1): bit 0 Num Lock, bit 1 Caps Lock, bit 2 Scroll Lock, bit 3
Compose, bit 4 Kana, bits 5..7 constant (0). Absolute: every LED's state is in every report. Sent with
SET_REPORT: `21 09 00 02 <iface> 00 01 00` + 1 data byte (HID Appendix C; Linux `usbkbd.c:341-345`:
bRequest 0x09, wValue 0x200, wLength 1), or on an interrupt OUT endpoint if the device declares one (HID 4.4).

Must the host send it for Caps Lock to work as a state? No: the state lives in the host. The Caps Lock key
is "Implemented as a non-locking key; sent as member of an array" (HUT footnote 6): it reports while held
like any key. "Synchronization between LED states and CAPS LOCK ... is maintained by the host and NOT the
keyboard" (HID Appendix C) and the keyboard "shall not maintain" the LED states without Set_Report (F.3).
So the host toggles its own flag on each press; sending the report only lights the lamp. Set_Report is
"Optional" for a boot keyboard in Appendix G, required if it declares the output report.

## 12. The interrupt IN endpoint

| speed | wMaxPacketSize limit | bInterval unit and range | period | source |
|---|---|---|---|---|
| low | <= 8 bytes | frames (1 ms), 1..255, but a low-speed endpoint may ask only 10..255 ms | bInterval ms | USB2 5.7.3, 5.7.4, Table 9-13 |
| full | <= 64 bytes | frames (1 ms), 1..255 | bInterval ms | same |
| high | <= 1024 bytes (bits 12..11 add transactions) | exponent, 1..16 | 2^(bInterval-1) x 125 us | same |

A boot keyboard's endpoint: HID's example has wMaxPacketSize 0x0008, bInterval 0x0A (HID E.5); QEMU's has
8 and 0x0A (full speed) or 7 (high speed, 8 ms). Linux `usbkbd.c` reads at most 8 bytes (`maxp > 8 ? 8 : maxp`).

xHCI endpoint context, Interval field (dword 0, bits 23:16): period = 125 us x 2^Interval (xHCI 6.2.3,
Table 6-8, 6.2.3.6). Table 6-12:

| endpoint | bInterval | Interval field | valid range |
|---|---|---|---|
| FS/LS interrupt | 1..255 (ms) | floor(log2(bInterval x 8)) ("round ... down to the nearest base 2 multiple of bInterval * 8", footnote 113) | 3..10 |
| HS (and SS) interrupt | 1..16 | bInterval - 1 | 0..15 |

Linux does exactly this: `xhci-mem.c` `xhci_parse_frame_interval` = clamp(fls(bInterval x 8) - 1, 3, 10);
`xhci_parse_exponent_interval` = clamp(bInterval, 1, 16) - 1. Examples: full speed bInterval 10 -> 80
microframes -> Interval 6 (8 ms); high speed bInterval 7 -> Interval 6 (8 ms). The other fields of the
context for this endpoint (Tables 6-9 to 6-11): EP Type 7 (Interrupt In) in dword 1 bits 5:3; CErr 3
(bits 2:1, footnote 112 "should set CErr to '3'"); Max Packet Size bits 31:16 = wMaxPacketSize bits 10..0;
Max Burst Size 0 for LS/FS; TR Dequeue Pointer with DCS in bit 0 (dword 2..3); Average TRB Length > 0 and
Max ESIT Payload (dword 4). The endpoint's index in the device context (DCI) = 2 x number + 1 for IN, so
endpoint 0x81 is DCI 3 (xHCI 4.5.1; from memory, section not re-read).

## 13. A Transfer Event for an interrupt IN endpoint

Transfer Event TRB, 16 bytes (xHCI 6.4.2.1, Tables 6-37 to 6-39):

Bytes 0..7: TRB Pointer, the address of the Normal TRB that completed (when ED = 0), 16-byte aligned.
Bytes 8..11: bits 23:0 TRB Transfer Length = the **residual** (bytes asked minus bytes received); bits 31:24
Completion Code. Bytes 12..15: bit 0 Cycle; bit 2 ED (1 = from an Event Data TRB, the pointer is then that
TRB's value); bits 15:10 TRB Type = 32; bits 20:16 Endpoint ID (the DCI, 3 for endpoint 0x81); bits 31:24 Slot ID.

So "a report handed up" = the buffer the Normal TRB pointed at, with length = asked - residual, plus slot
and endpoint. The event does not carry the data.

| code | name | for an interrupt IN |
|---|---|---|
| 1 | Success | all bytes asked were received |
| 13 | Short Packet | fewer bytes than asked; residual says how many fewer; data is valid |
| 6 | Stall Error | device answered STALL; endpoint goes to Halted; needs Reset Endpoint then (USB) CLEAR_FEATURE(ENDPOINT_HALT) and Set TR Dequeue Pointer |
| 4 | USB Transaction Error | no valid answer after CErr tries; endpoint Halted |
| 3 | Babble Detected | device sent more than asked; endpoint Halted |
| 2, 5 | Data Buffer Error, TRB Error | controller could not keep up; a bad TRB (endpoint goes to Error) |
| 26, 27, 28 | Stopped, Stopped - Length Invalid, Stopped - Short Packet | after a Stop Endpoint command |

(Table 6-90; halting on 6/4/3: Table 6-8 "Running to Halted transition is forced by the xHC if a STALL
condition is detected"; the recovery sequence is xHCI 4.6.8, from memory.) A NAK is not an event: the TRB
stays pending until the device has a report. QEMU (`hcd-xhci.c` `xhci_xfer_report`): an event is written
only if the TRB has IOC set (or ISP on a short packet, or on error); length = asked - received; code 13
when received < asked; ptr = the TRB's address.

## 14. QEMU 8.2.2 `usb-kbd`

Source: `hw/usb/dev-hid.c`, `hw/input/hid.c`, `hw/usb/desc.c`, `hw/usb/core.c` at tag v8.2.2.

- idVendor 0x0627, idProduct 0x0001, bcdDevice 0; strings: 1 "QEMU", 4 "QEMU USB Keyboard", 8 "HID
  Keyboard", 11 = serial ("68284" then rewritten by `usb_desc_create_serial` to include the bus path).
- Speed: property `usb_version` defaults to 2, so the device offers full **and** high speed;
  `usb_pick_speed` takes the fastest the port also has. On `qemu-xhci` (USB2 ports are low+full+high,
  `hcd-xhci.c:3360-3363`) it attaches at **high speed**. `-device usb-kbd,usb_version=1` forces full speed.
- qemu-xhci has 4 USB3 + 4 USB2 ports (`p2`, `p3` default 4) with the USB3 ones first (`XHCI_FLAG_SS_FIRST`,
  `hcd-xhci-pci.c:246`), so the first USB2 device shows on **port 5** with PORTSC speed 3 (high).
- Descriptors at high speed, computed from the structures (bytes not captured from a run):

| descriptor | bytes |
|---|---|
| device (18) | `12 01 00 02 00 00 00 40 27 06 01 00 00 00 01 04 0B 01` |
| configuration (9) | `09 02 22 00 01 01 08 A0 32` (wTotalLength 34, value 1, remote wakeup, 100 mA) |
| interface (9) | `09 04 00 00 01 03 01 01 00` |
| HID (9) | `09 21 11 01 00 01 22 3F 00` (HID 1.11, country 0, report descriptor 63 bytes) |
| endpoint (7) | `07 05 81 03 08 00 07` (IN 1, interrupt, 8 bytes, 2^6 x 125 us = 8 ms) |

  At full speed (`usb_version=1`): device `12 01 00 01 00 00 00 08 27 06 ...` (bcdUSB 1.00,
  bMaxPacketSize0 8; `desc.c` writes bcdUSB 0x0200 instead when the `msos-desc` property is on, its
  default), endpoint `07 05 81 03 08 00 0A` (10 ms).
- Report descriptor (63 bytes, `qemu_keyboard_hid_report_descriptor`), equal to HID Appendix B.1:
  `05 01 09 06 A1 01 75 01 95 08 05 07 19 E0 29 E7 15 00 25 01 81 02 95 01 75 08 81 01 95 05 75 01 05 08
  19 01 29 05 91 02 95 01 75 03 91 01 95 06 75 08 15 00 25 FF 05 07 19 00 29 FF 81 00 C0`.
- Report: 8 bytes (`hid_keyboard_poll`): byte 0 modifiers, byte 1 = 0, bytes 2..7 keys; all six 0x01 when
  more than 6 keys are held. **One queued key event is consumed per poll**, so each report differs from
  the last by one key or one modifier. Queue: 16 events; more are dropped.
- Reset state (`hid_reset`): protocol = 1 (report), idle = 0. SET_PROTOCOL is honoured in the sense that
  the value is stored and GET_PROTOCOL returns it, but the report is the same 8 bytes in both protocols.
  SET_IDLE is honoured: idle 0 = the endpoint NAKs until a key event; idle n = also re-sends after n x 4 ms.
  GET_REPORT returns the same 8 bytes (and consumes an event); SET_REPORT's first byte sets the LEDs
  (0x01 Num, 0x02 Caps, 0x04 Scroll); GET_IDLE works; anything else stalls. An OUT token on the endpoint stalls.
- The xHCI model reads Interval as `1 << ((ctx[0] >> 16) & 0xff)` microframes and polls on that timer
  (`hcd-xhci.c:1126, 1739-1778`).

## 15. Sending a key to `usb-kbd` without a display

- Command line: the keyboard must be added, `-device qemu-xhci,id=xhci -device usb-kbd,bus=xhci.0`
  (`docs/system/devices/usb.rst` uses `bus=xhci.0`; with one USB bus `bus=` may be left out, from memory).
- HMP: `sendkey keys [hold_ms]`, keys joined with `-` are pressed together, default hold 100 ms
  (`hmp-commands.hx`). Needs a monitor: test.sh's `-monitor none` must become e.g. `-monitor
  unix:PATH,server,nowait` or `-monitor stdio` (option forms from memory).
- QMP: `{"execute":"send-key","arguments":{"keys":[{"type":"qcode","data":"a"}]}}`, optional `hold-time`
  ms; or `input-send-event` with a list of `{"type":"key","data":{"down":true,"key":{"type":"qcode","data":"a"}}}`
  for separate press and release (`qapi/ui.json`). Needs `-qmp unix:PATH,server,nowait` (or `-qmp stdio`)
  and the `qmp_capabilities` command first (from memory). QKeyCode names: letters `a`..`z`, digits `0`..`9`,
  `ret`, `spc`, `esc`, `tab`, `backspace`, `shift`, `shift_r`, `ctrl`, `alt`, `alt_r`, `minus`, `equal`,
  `comma`, `dot`, `slash`, `semicolon`, `up`, `down`, `left`, `right`, `delete`, `caps_lock` (`ui.json` QKeyCode).
- Routing with `-display none`: both paths call `qemu_input_event_send_key(NULL, ...)`; with no console
  given, `qemu_input_find_handler` (`ui/input.c`) takes the first registered handler that accepts key
  events and is not bound to a console. Handlers are registered by devices (`hid_init`), not by displays,
  so no display is needed. On `virt` there is no PS/2 keyboard; `usb-kbd` is the only key handler unless
  another (`virtio-keyboard`) is added. Read from the source; **not run**.
- Events are dropped while the machine is not running (`qemu_input_event_send`: `!runstate_is_running()`),
  and silently when the keyboard's 16-event queue is full.
- Expected reports for `sendkey a` (derived by reading `hid.c`, not captured): `00 00 04 00 00 00 00 00`,
  then about 100 ms later `00 00 00 00 00 00 00 00`. For `sendkey shift-a`: `02 00 00..`, `02 00 04 00..`,
  `02 00 00..`, `00 00 00..` (keys released in reverse order, `qmp_send_key`).

## 16. Real keyboards that fail boot protocol or need the report descriptor

- FreeBSD `ukbd.c` (BSD-2-Clause, 2,373 lines): uses the **report** protocol with the parsed descriptor by
  default and forces boot protocol only for quirk `UQ_KBD_BOOTPROTO` or when the descriptor gives no key;
  its quirk table (`sys/dev/usb/quirk/usb_quirk.c`) lists one such device, Logitech G510S. It also accepts
  HID interfaces that are not subclass 1 if the descriptor describes a keyboard, and refuses an interface
  that is both keyboard and mouse.
- Linux: `usbkbd.c` (GPL-2.0-or-later, 398 lines) is the boot-only driver; its Kconfig text says it is
  "almost certainly not what you want ... mostly useful for embedded applications or simple keyboards".
  `usbhid` sets `HID_QUIRK_NOGET` for every boot keyboard and mouse: "Many keyboards and mice don't like to
  be polled for reports" (`usbhid/hid-core.c:997-1003`), so GET_REPORT should not be relied on.
  `hid-quirks.c` lists keyboards needing `HID_QUIRK_NO_INIT_REPORTS` / `ALWAYS_POLL` (Corsair K65/K70/K95
  RGB, Strafe; Holtek; Microsoft Type Cover): these are report-protocol quirks, not boot failures.
- OpenBSD `ukbd.c` (581 lines) + `hidkbd.c` (804 lines; NetBSD-derived, 2-clause BSD): Set_Idle(0), report
  descriptor parsed; Apple keyboards need extra handling (Fn key, ISO variants).
- From the specifications: a composite keyboard has several interfaces (the boot one is found by walking
  every interface, not only the first); keys outside page 0x07 (media keys) are on another interface or
  report ID and never appear in boot reports; more than 6 keys cannot be shown (rollover).
- A named list of keyboards whose boot protocol is broken, NKRO keyboards that send nothing in boot mode,
  keyboards behind an internal hub: **not found** in a fetched source.

## 17. Low- and full-speed keyboards on a root port

- xHCI itself: a USB2 root port carries low, full and high speed with no companion controller; PORTSC's
  Port Speed reads 1 = full, 2 = low, 3 = high, 4 = SuperSpeed (xHCI Table 7-13). The slot context's Speed
  field takes the same value; Root Hub Port Number is the port (xHCI 6.2.2, from memory).
- `qemu-xhci`: yes. USB2 ports accept low, full and high (`hcd-xhci.c:3360-3363`) and PORTSC shows the
  speed (`xhci_port_update`). But QEMU's `usb-kbd` is never low speed: full or high only (see 14).
- Pi 4 (VL805): **the four USB 2.0 sockets are not root ports.** `lsusb -t` on a Pi 4 shows the USB2 root
  hub with **one** port (`xhci_hcd/1p, 480M`) and on it "ID 2109:3431 VIA Labs, Inc. Hub", 4 ports, where
  full-speed devices hang (`12M`) (https://github.com/raspberrypi/linux/issues/3962). A keyboard in any
  socket is therefore behind a high-speed hub, and a low/full-speed one goes through that hub's transaction
  translator (slot context: Route String, Parent Hub Slot ID, Parent Port Number, xHCI 6.2.2). This
  contradicts decision D3 (hubs are out) for the Pi 4. The USB3 root hub has 4 ports (`4p, 5000M`), but
  they carry only SuperSpeed.
- Whether a VL805 root port would take a low-speed device directly: moot on the Pi 4 for the reason above;
  for the chip in general, **not found**.

## 18. A permissively licensed reference driver

| file | licence | lines | what it is |
|---|---|---|---|
| OpenBSD `sys/dev/hid/hidkbd.c` | 2-clause BSD (NetBSD Foundation) | 804 | report decode: diff, rollover, repeat hooks, LEDs |
| OpenBSD `sys/dev/usb/ukbd.c` | ISC + 2-clause BSD | 581 | USB attach, Set_Idle, Apple quirks |
| OpenBSD `sys/dev/usb/ukbdmap.c` | 2-clause BSD | 1,252 | layout tables **indexed by HID usage** (US, ES, DE, FR, UK, ...) |
| FreeBSD `sys/dev/usb/input/ukbd.c` | BSD-2-Clause | 2,373 | boot + report protocol, repeat, usage -> AT scancode table `ukbd_trtab` |
| TinyUSB `src/class/hid/hid_host.c` + `hid.h` | MIT | 858 + 3,014 | host HID: Set_Idle, Set_Protocol(boot by default), `HID_KEYCODE_TO_ASCII` |

GPL, for facts only, not to write from (docs/drivers.md): Linux `usbkbd.c` (398), U-Boot `common/usb_kbd.c` (730).

## 19. A second implementation for test vectors

- Reports and descriptors: **QEMU itself** (GPL-2.0-or-later; used as a tool, not copied): `hid.c` builds
  boot reports from key events and `desc.c` builds the configuration from structures; the bytes in 14 and
  15 are its output. A capture can be taken with the device property `pcap=FILE` (`hw/usb/bus.c`
  `DEFINE_PROP_STRING("pcap", ...)`) and read with Wireshark/tshark's USB HID dissector (tool behaviour
  from memory).
- Usage -> character tables: Adafruit `keyboard_layout_us.py` (MIT, ASCII -> usage + shift, 128 entries);
  TinyUSB `HID_KEYCODE_TO_ASCII` / `HID_ASCII_TO_KEYCODE` (MIT); OpenBSD `ukbdmap.c` (BSD, US and ES).
  They were written independently and agree on all 95 printable US codes (checked here by script for
  Adafruit against the table of 7; TinyUSB by eye for 0x28..0x38 and the keypad).
- Usage -> Linux keycode: Linux `usbkbd.c` `usb_kbd_keycode[256]` and `hid-input.c` `hid_keyboard[]`,
  with `include/uapi/linux/input-event-codes.h` for the names (GPL: use as an oracle only).
- Report diffing: HID Appendix C's own table of 12 successive reports (RALT, A, X, B, Q phantom, releases)
  is a ready vector with the expected events, from the specification.
- Real devices: `lsusb -v` prints the parsed descriptors, `usbhid-dump` / `/sys/kernel/debug/usb/usbmon`
  the raw reports (tool behaviour from memory; no capture was fetched).

## Not found

- 4: a typical or largest wTotalLength of real keyboards (only the 16-bit limit and QEMU's 34 and 8192).
- 5/13: xHCI **1.2c** text; revision 1.2 (May 2019) was read instead. Section numbers may differ in 1.2c.
- 7: a source for the Spanish layout's AltGr+E = € and for what is printed on the keycaps; the two tables
  found disagree on AltGr for 6 7 8 9 0 ' ¡.
- 8: a fetched source for the Ctrl+letter rule and for xterm's Home/End/F1 sequences (from memory).
- 9: a fetched source for BIOS and Windows typematic defaults (from memory).
- 14/15: nothing was run; descriptor bytes are computed from the source, the report sequences derived by
  reading. The serial string after `usb_desc_create_serial`, and the exact `-monitor`/`-qmp` option forms.
- 16: a named list of keyboards that fail boot protocol (NKRO, internal hub); only FreeBSD's one quirk entry.
- 17: whether a VL805 root port takes a low-speed device directly; the Pi 5's USB topology.
- 19: an actual capture (usbmon/lsusb) of a real keyboard.
