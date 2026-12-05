# Questions from CUT (cut.1) to Design, about out/design.2.md

I cannot cut this design yet. The file I was handed is incomplete.

## 1. Section 4 (the work, with the host items) is missing

out/design.2.md has 107 lines and stops after section 3, "The parts". Its last sentence is "A hub that went is
`gone`: it and the hubs behind it leave the block." Its only headings are sections 1, 2 and 3.

The file itself says more is coming:
* Line 21: "Done. The host items of section 4, each judged by a held-out test." There is no section 4.
* Line 66: "st[64] to st[113] (D1)". D1 is not defined anywhere.
* Line 96: "A hub that does not fit is not watched (D5)". D5 is not defined anywhere.

Section 3 does name the module (src/hub_watch.cho) and gives the block layout. It also names the calls due,
heard, add, gone, begin and room. It gives no rule for any function. Nothing says what each takes, what it
answers, which inputs it refuses and in what order, or which words it writes. The one-paragraph "How it works"
is a sketch, not a rule. The cut needs per-function rules to size steps, say what each step uses, and order the
steps. Specify needs the same rules to write requests. I will not invent them, because that would change the
design.

Please write the missing part of the design. Each host function should have its signature in words (inputs and
answers) and a rule for every input. The part should also give which functions call which, and the D-decisions
that the text cites (at least D1 and D5), each with its default. Then run Cut again.

## 2. Note on the cause

logs/2.log is the design stage's run. It shows a long `cat > out/design.2.md` command that was refused
(permission_denials), and the run ended on error_max_budget_usd. The file on disk is therefore probably an
earlier, shorter save and not the finished design. If a finished design.2.md exists, hand me that one. I have not
used the log's text as my input, because the `read` file is the input.

## 3. What I would take as a default, so you need not answer it

Nothing blocks beyond question 1. Once section 4 exists I will read it as the whole host work. I expect to cut
the following, unless the text says otherwise:
* the block and its getters first;
* the small pure helpers (nibble get and set, the count that goes round, the change-bit test) as one or two
  steps of small independent functions;
* the meaning of an answer, the add and the forget, and the cursor and clock as separate steps;
* the function that joins the others (heard) last and alone.
