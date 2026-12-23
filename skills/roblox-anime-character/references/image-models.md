# Which image model, and how to ask it

The skill needs three things from an image model: it **edits a picture you give it** (not only makes new ones), it takes **a second picture as reference**, and it gives back **at least 2K, better 4K**. Any that can do this works. Ask the person which one they have; many are paid, and they pay.

| Model | Good for | Mind |
|---|---|---|
| **Nano Banana 3** (default) | all three jobs; holds places very well, draws clean anime, 4K | does exactly what the words say, so read them twice; shifts colours a little |
| Older or smaller Nano Banana versions | faces, small mends, cheap tries | 1K to 2K, loses small pieces on a sheet |
| GPT Image | concepts, following long lists | tends to re-lay a sheet: check that nothing moved |
| Seedream, Flux with editing, Qwen Image Edit and the like | concepts and faces in a style of their own | check size and how many reference pictures they take |
| A model on the person's own machine | free tries | needs an edit mode or a control for places |

Models change every few months. If the person names one you don't know, look up its current page: does it edit, how many reference pictures, which sizes, what does one picture cost.

## Three ways to reach it

1. **A connected tool** in this session (for example Higgsfield, Krea, fal, Replicate or Google through a connector). Use what is there. Read the model's own description first, send the pictures in the order the request talks about them, and ask for the size by name (`4K`, `1:1`, `21:9`).
2. **By hand.** Write the request into `C/requests/<name>/prompt.txt`, put the pictures beside it with numbers in front of their names (`1_layout.png`, `2_concept.png`), and ask the person to run it in the app they like and save the result into the same folder. This always works.
3. **An API key the person already uses.** They set it up themselves, in their own environment. Never ask for a key in the chat, never write one into a file.

Before the first paid picture, say what the whole character will cost: four to six pictures. Before each further try, say why.

## What makes a request work

- **Say what each picture is**, first thing, in order: "The first picture is the unfinished sheet ... The second picture is his approved drawing."
- **Split it in two lists**: what stays exactly as it is, and what you want made better. Most bad results come from a missing first list.
- **Describe, don't judge.** "One heavy black stroke that slopes to the nose" works. "Cool eyes" doesn't. "Epic, high quality, masterpiece" does nothing.
- **One picture, one job.** Concept, sheet, face, blink: four requests.
- **Only your own pictures go out.** A picture of a known character comes back as that character, whatever the words say.
- **A leave-out list at the end**, made of what this model did wrong before.
- When a result is nine tenths right, mend the tenth by hand. A new try changes the nine.

## Keep

For every picture: the request, the pictures sent, the untouched result, the model's name, what it cost. That is how the next character gets better, and people like to see it.
