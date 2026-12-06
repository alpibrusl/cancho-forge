
step 1: sound. Worked: slot_size 1→64, 128→128, 800→1024, 1600→2048, 3072→4096, and 3073 or 0 → -1. tds_in_ring checks room (-1), then slot (-3), then the division and tds < 2 (-2). The `slot < 1` -3 is a guard against dividing by zero. The design gives no answer for it, and slot_size never yields it. td_buffer: range -1, otherwise buffers + i*slot.

step 2: sound. Refusals in the design's order. Both worked values check: t=1 gives 0x80001425, and t=3 gives 0x80021425 (0x20000 added). The buffer-crossing rule matches the design.

step 3: sound. Refusals -1 to -9 in the design's order. Alternate 3: p=0x320, m=0, E=0, x=800. o[0]=0. o[1]=0x28|(0x320<<16)=0x03200028. o[2]=0x1050001. o[3]=0. o[4]=0x03200320, all as in the design. Alternate 6: packet 0x1400 gives p=1024 and m=2, so x=3072=0xc00. o[1]=0x28|0x200|0x04000000=0x04000228. o[4]=0x0c000c00. Both match.

step 4: sound. stop_endpoint matches H5 exactly. input_flags matches H6 for dci and drop. The added length check -3 comes last, so the design's answers hold for every dci and drop. The design's own H6 text (section 4, question 4) put it first. Nothing in the in/usb-isoch.md cut table contradicts the last-place reading, and it changes no caller-visible answer the design gives.

step 5: sound. Order is -1, -2, -5, then -3 for named answers. The table matches design section 6. The design's own "the order" is stated consistently in two places.

step 6: sound. Worked through the examples: Success with i=5, expect=2, tds=8 gives w[0]=3, w[4]=6, w[2]=800. Short Packet with r=100 gives 700, and r=900 gives -4 with nothing written. Stopped with i=0 gives w[0]=6, w[4]=0, w[1]=0, w[5]=0. Missed Service and Ring Overrun match the table. The call form (a `&!w` slice passed to a `&w` parameter) was checked by compiling.

Lesser things I saw and did not ask about:
- spec/05 describes the answer-1/2 pointer exemption in a way the design's table also implies, but the design's prose "for answers 0 and 3" is the only basis for it, and both agree.
- Stopped events (answer 3) check the TD and set w[4]=i. The design states this, and step 6 follows it.
- Check values in spec/03 point at the design's section 4 for exact inputs. The Judge must take ring 0x1050000 and cycle 1 from there, because spec/03 itself does not state them. This is minor.
- design.1.md section 4 says H4's -3 comes "after the table". The request's classification order is consistent with that reading.
- stub/tests/callcheck.cho is a temporary file outside the cut, which is harmless.

verdict: the requests can be built from. Each rule agrees with the accepted design, every signature has its regions in its own list, and Specify reports the stubs compiling with exit 0.

