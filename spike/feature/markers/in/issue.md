# uvc_check.markers: allow the camera's zero padding after FF D9 (correction for Forge)

`uvc_check.markers` (src/uvc_check.cho, built by Forge's feature pipeline for #194, brought in by #200) refuses most whole pictures from the robot's camera.

## What it does now

It answers -3 unless the last two bytes of the picture (`pic[n - 2]`, `pic[n - 1]`) are FF D9.

## What the camera sends

The camera pads its MJPEG pictures with zeros to a multiple of 8 bytes, so most pictures end FF D9 and then zeros (docs/uvc.md section 9):

- Linux (`v4l2-ctl`, the same camera model on the Pi 5, MJPEG 320 x 240 at 5 a second): only 6 of 40 frames end exactly with FF D9. Every length is a multiple of 8.
- The kernel on the Pi 4: 10 of 75 pictures end exactly with FF D9, and 26 of 193 in a longer run. Every length is a multiple of 8.

The others are refused with -43 (-40 + -3 in `uvc_stream`), although they are whole: their CRC-32 matches Python's `zlib.crc32` and Pillow decodes them at 320 x 240.

## The correction

A picture passes when it starts FF D8 and its last FF D9 is followed by nothing but zero bytes, up to `n`. The rest of the contract stays the same: nothing written, no trap on any bytes, the same answers for everything else (-1 for a bad `n`, -2 for no FF D8, -3 when there is no FF D9 or a non-zero byte follows it).

Tests to add, beside the existing ones:
- FF D8 … FF D9 00 00 00 passes.
- FF D8 … FF D9 00 01 is refused with -3.
- A picture of only FF D8 and zeros is refused with -3.
- FF D8 FF D9 with `n` = 4 still passes.

## Where it goes

This is a correction for Forge's pipeline (`forge/features/usb-cameras`), the way the module was made: a request, built and tested by cancho-code. It is not to be patched by hand in the kernel. Once it lands, `uvc_stream.markers_only` and `uvc_stream.checked` need no change.


