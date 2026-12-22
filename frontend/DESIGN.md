# AMA design system

How the web app looks, why, and how to add to it. The same design is in Figma: [AMA screens and components](https://www.figma.com/design/fgEdTaZfsdvwBpdJAbvhCp). The code is the reference: [`src/styles/tokens.css`](src/styles/tokens.css) for values, [`src/components/ui.tsx`](src/components/ui.tsx) for parts. If this page and the code disagree, fix this page.

## Who it is for

Someone at home whose appliance has stopped working, often with a phone in one hand. They want three things: what is wrong, what to do now, and whether it is safe. Each screen answers one of these first.

## Principles

1. **One thing to do now.** The current step is the only panel in a conversation. Finished steps fold to a line. A new screen has one primary button at most.
2. **One column, in the order of the work.** Which machine, what is wrong, what AMA found, the steps, the one to do now. Nothing stands beside it that repeats it: a case panel did, and was removed on 2026-12-22 because it showed the device, steps and sources a second and third time.
3. **Safety outranks everything.** Warnings come before the instruction they belong to. A safety stop fills the column, does not animate, and is announced to screen readers.
4. **Show the source, never decorate it.** Every claim that has a citation shows it. We show only what the API returns: no invented ratings, confidence, page numbers or progress.
5. **The appliance is on screen.** People recognise their machine faster than its name, so each device has a drawing, and its display shows the user's own error code. The drawing never points at a part: the API does not say where parts are.
6. **Say a thing once.** One indicator for a fact, one line for an edge. If a box, tint or icon can go and the screen still reads, it goes.
7. **Colour has a meaning.** Paper, ink and one accent. See "Edges, colour, icons".

## Identity

| Element | Meaning | Use |
|---|---|---|
| **Appliance** (`<Appliance>`, `<DevicePlate>`) | The user's machine: washer, air conditioner, refrigerator, television | Device choice (the four stand on one floor, `.devices`), the head of a session, hand-off sheet, sign-in: only where there is room to see it. Lists use the line icon (`<DeviceIcon>`). An ink line over loose patches of colour, from the `--d-*` tokens; honey appears only there. Where there is room they stand before a wall and on a floor (`--plate`, `--plate-2`). A new category needs a drawing in `Appliance.tsx` and an icon in `icons.tsx` |
| **Dial** (`<Dial>`) | The programme knob of an appliance; the AMA mark | The logo, the hand-off sheet on paper, and the waiting state, where it turns. Do not add it as decoration elsewhere |
| **Paper and ink** | A repair manual that talks: ivory paper, dark ink | Every surface, line and text colour |
| **Pine** (`--brand`, `--accent` as text) | AMA itself. Green also keeps red free for danger | The dial, the send button, links, the page you are on. Other buttons are ink. What is chosen is pale green with a green edge, so it does not compete with the main button |
| **Newsreader** | The voice of AMA. A text serif whose stacked marks (ẫ, ưỡ, uỷ) stay clear; it thins at large sizes by itself (`opsz`) | Page names, headings, answers, the step to do, quotes from a source. Weights 400 and 500 |
| **Be Vietnam Pro** | The voice of the interface, drawn for Vietnamese | Buttons, fields, lists, labels, metadata, and what the user wrote. JetBrains Mono for codes |

### What we learned from Claude

The team asked for the quality of the Claude interface in our own colours (2026-12-22). We measured what is public: the pages of claude.com in the browser, and the [design guidelines](https://claude.com/docs/connectors/building/mcp-apps/design-guidelines) that Anthropic publishes for apps inside Claude. The newest version (the "new look", in beta since 4 December 2026) comes from its [help article](https://support.claude.com/en/articles/18694317-get-started-with-the-new-look-in-claude) and [published screenshots](https://www.testingcatalog.com/anthropic-rolling-out-a-new-look-for-claude-on-the-web/); the signed-in app was not opened. We took the rules, not the assets: the mark, drawings, fonts, colours and code here are our own or openly licensed.

| Measured | Ours |
|---|---|
| Three surfaces a step apart: page, sunken, white | `--bg`, `--bg-sunken`, `--surface` |
| Lines are the ink at 15 to 40% | `--divider`, `--border`, `--border-field` |
| Buttons 36 px high, radius 8, 15 px medium; the main one is ink | `.btn` (44 px on touch screens) |
| Radii 4, 6, 8, 10, 12; 16 to 32 for a large card | `--r-s` 6, `--r-m` 8, `--r-l` 14, `--r-xl` 18 |
| Shadow `0 4px 24px` at 5% | `--e-box` |
| Few text sizes; weights 400 and 500 | Sans 13, 14, 16; serif 19, 22, 30, 34. A session shows 10 styles (14 before the review), a list 6 |
| Headings in a serif, controls in a sans | Newsreader, Be Vietnam Pro |
| One choice of a few: a white key in a grey slot | `Tabs` |
| Muted colour panels behind a drawing | `--plate`, `--plate-2` |
| Sign-in: a white card beside a large picture | `/login` |
| Changes in 0.15 to 0.25 s | `--fast`, `--base` |
| New look: "New" as its own row, recent chats under one heading, pages at the foot. Each session has a dot for its state | `Shell` |
| New look: a second button is a grey key without a line | `--key` |
| New look: a finished step is marked by a circle | `StepIcon` |
| New look: pages in a tab bar at the bottom of a phone | `.tabbar`; a conversation has its message box there instead |

## Edges, colour, icons

We measured 19 live products (Vercel, ChatGPT, Perplexity, Notion, GitHub, Stripe, Linear, Attio, iFixit, Airbnb and others) in the browser on 2026-12-22, and took the rules they share.

| | What they do | Our rule |
|---|---|---|
| Border | 1 px, solid, one grey, about black at 5 to 15% | `1px solid var(--border)` around an object, `var(--divider)` between its parts. Nothing thicker, no side stripes |
| Shadow | Soft and wide, or none | `--e1` on the chosen tab, `--e-box` under the message box and the current step, `--e2` only for what floats: menus, dialogs, the source card |
| Radius | Buttons 6 to 10 px, boxes 8 to 14 px, few values | `--r-s` 6, `--r-m` 8 (buttons, fields, notices), `--r-l` 14 (cards, menus, tiles), `--r-xl` 18 (the message box). A part inside another takes the smaller one |
| Greys | Mixed from the brand's ink (Perplexity, Stripe) or neutral, never two temperatures | Every grey has a trace of green. No blue or pure grey |
| Buttons | One solid button in a view | Ink (`--solid`). A second action is a grey key (`--key`), never a coloured tint |
| Accent | One, used little | Pine. Red means danger and nothing else. A focused field has an ink edge: a coloured edge is kept for an error |
| Status | A small dot, icon or word | `Badge` is a dot and a word. Only a safety warning gets a tinted box, with a line of its own hue |
| Icons | 16 px, line about 1.3 px, in the colour of the text or one step lighter | `.lucide` in `base.css` sets this once: do not pass `size` or `strokeWidth`. 18 px in icon-only buttons |
| Where icons go | Navigation, fields, menus, warnings, external links | Not in front of every label, never in a coloured circle or square, never two colours |

## Tokens

Only `tokens.css` may hold raw colours, durations and shadows. `light-dark()` holds both colour schemes in one place, so a component that uses tokens gets dark mode for free.

| Group | Tokens | Notes |
|---|---|---|
| Surfaces | `--canvas`, `--bg`, `--bg-sunken`, `--surface`, `--surface-raised`, `--hover`, `--selected` | From back to front. `--bg-sunken` is the user's message and the plate behind a drawing |
| Text | `--text`, `--text-2`, `--text-3` | Content, supporting, metadata. All reach 4.5:1 on `--bg` and `--surface` |
| Lines | `--divider`, `--border`, `--border-field` | Between rows, edge of a card or button, edge of a form field (3:1) |
| Brand | `--brand`, `--brand-strong`, `--on-brand` (shapes); `--accent`, `--accent-soft` (text, a ticked choice); `--solid`, `--solid-strong`, `--on-solid` (the main button) | |
| Drawings | `--d-line`, `--d-body`, `--d-shade`, `--d-warm`, `--d-sage`, `--d-screen`…; `--plate`, `--plate-2` | Only in `Appliance.tsx` and the panel behind a drawing |
| Meaning | `--ok`, `--warn`, `--danger`, `--stop`; `-soft` and `-line` for the box of a warning or error; `--caution` for the amber dot | Fixed, safety note, destructive or failed, safety stop |
| Type | Serif: `--t-display`, `--t-page`, `--t-title`, `--t-prose`, `--t-instruction`. Sans: `--t-heading`, `--t-body`, `--t-ui`, `--t-label`, `--t-meta` | Use as `font: var(--t-ui)`. `--t-instruction` is for the current step only |
| Space | `--s1` to `--s16` | 4 px steps |
| Shape, depth | `--r-s` to `--r-xl`; `--e1`, `--e-box`, `--e2` | See above |
| Motion | `--fast`, `--base`, `--slow`, `--ease` | |
| Sizes | `--hit` (44 px), `--measure` (44 rem), `--head`, `--sidebar`, `--rail`, `--tabbar` | |

Never use a meaning colour for decoration, and never rely on colour alone: a status has a word, a warning has an icon.

## Components

| Need | Use | Rule |
|---|---|---|
| Action | `Button` (`primary`, `secondary`, `ghost`, `danger`, `stop`) | The label says what happens: "Xóa phiên", not "OK". While its action runs, pass `busy`: a ring appears, the words and the focus stay, more presses are ignored |
| Link that looks like a button | `<Link className={btn("primary")}>` | |
| Icon-only action | `IconButton` | `label` is required; it is also the tooltip |
| Form field | `Field` with an input or `Select` | Label above. A placeholder is an example, never the label. `error` replaces the hint: say what to enter, focus the first wrong field, and check again while the user corrects it |
| Name of the page | `PageTitle` | Every page has its own; a diagnosis uses its title |
| Filter a list | `SearchField`, `Tabs` | Search ignores accents through `matches()` in `lib/search.ts` |
| Device | `DeviceIcon` in a row, `DevicePlate` (default, `large`) where there is room | |
| Name and value | `<dl className="facts">` | Device, hand-off, source |
| Suggested question | `.examples` | One of each device, or three of the chosen one. One tap sends it, so it must read as a complete question |
| Status | `Badge` with a `Tone` | The tone comes from `lib/labels.ts`, not from the page |
| Message in the page | `Notice` | `role="alert"` only when the user must act now |
| Message after an action | `toast()` | Never for errors: they stay beside their cause |
| Nothing to show | `EmptyState` | Say why it is empty and what to do next. A first visit gets an appliance drawing (`art`). A search with no hit in this tab points to the tabs that have one |
| A page that did not load | `LoadError` | Something deleted offers the way back; a lost connection or a server fault offers "Thử lại" |
| Loading | `Skeleton` | |
| Ask before deleting | `Confirm` | Names the item and says it cannot be undone. Also for a status that cannot be left again. Never `window.confirm`. Afterwards call `focusTitle()` if the focused row is gone |
| Focused task | `Dialog` (`sheet="photo"` = one large picture, a bottom sheet on phones) | Native `<dialog>`: focus, Escape and the Android Back button come for free. On phones the sheet can be pulled down by its head |

### Where the patterns come from

We studied these and rebuilt the pattern with our own tokens; no code or artwork is copied.

| Part | Studied |
|---|---|
| Sidebar, plain history without icons | ChatGPT, Perplexity |
| Overall look, start page, message box, serif answer, tabs, sign-in | Claude (see above) |
| Steps | iFixit guides |
| Sources | Perplexity |
| Buttons, notices | Vercel Geist, shadcn/ui, Primer |
| Lists | Stripe docs, Primer, shadcn/ui |
| Read the step aloud, photo zoom, busy button, password field, character count, offline line, pull-down sheet, "nothing in this tab" | [Lucian UX/UI Prompt](https://lucianlabs.dev/uxui-prompt) (MIT) nos. [476](https://lucianlabs.dev/uxui-prompt/#476), [061](https://lucianlabs.dev/uxui-prompt/#061), [438](https://lucianlabs.dev/uxui-prompt/#438), [404](https://lucianlabs.dev/uxui-prompt/#404), [434](https://lucianlabs.dev/uxui-prompt/#434), [467](https://lucianlabs.dev/uxui-prompt/#467), [091](https://lucianlabs.dev/uxui-prompt/#091), [336](https://lucianlabs.dev/uxui-prompt/#336), [092](https://lucianlabs.dev/uxui-prompt/#092) |
| Rules for form states, sheets and critique | [Taste skill](https://github.com/Leonxlnx/taste-skill) 2.6 |

### Product parts

`Appliance` (drawings and tiles), `Shell` (sidebar, menus, sign-in check), `Composer`, `Reply` (finding, step, safety stop, endings), `Evidence` (markers, source card, source list), `SlotPicker`, `PhotoUpload`, `Report` (sheet for a technician), `Thinking`, `StateBar`, `ReadAloud` (the current step, warnings first; only where the device has its own Vietnamese voice, so no text leaves it).

## When something goes wrong

| What | What the user sees | Where |
|---|---|---|
| No connection | A line over the page; what they typed stays | `Shell` |
| No answer, or not from our server | A Vietnamese message that says what to do | `ok()` in `lib/api.ts` |
| Signed out while working | The sign-in page says why, then brings them and their text back | `SIGNED_OUT`, `lib/draft.ts` |
| Answer lost on the way, or the session changed in another tab | The page loads the session again before it says anything failed. If the answer comes later, the error and the text are taken back, so nothing is sent twice | `follow()` and `missed` in the session page |
| Left or reloaded while waiting | The wait is still there on return, then the answer | `wait()`, `resumeWait()` in `lib/draft.ts` |
| A message failed after the user left its page | Its text and the reason are there on return | `keepDraft()` |
| The server keeps an ended session closed (409, before agent-design.md rows 23–24) | A toast says so, and the answer comes in a new session about the same machine | `goOn()` in the session page |
| Another person signs in on the same tab | Nothing of the first one is left | `forgetAll()` |
| A photo of the wrong type or over 8 MB | Told before anything is sent | `photoProblem()` |
| A page crashes | A way to open it again; the sidebar stays | `app/error.tsx` |

## Steps, safety and endings

| Case | Rule | Where |
|---|---|---|
| Which answer is the main button | "Chưa, sang bước tiếp theo" until the last step, then "Đã hết lỗi": the solid button is the likely one, and pressing the other by mistake would end the session | `likely` in `Reply` |
| Sources of the step to do now | Under its buttons; the numbers stay beside every claim | `inStep` |
| A finished step | A row with a grey check, "Đã làm, chưa hết lỗi". Green only for the one that worked | `StepIcon` |
| Its safety warning | Never folds away, words unchanged. While a step is being done it stands in that card, under "Đã nhắc ở bước trước"; not above a step that switches the machine on again, where it would contradict it. Otherwise the last step that had it shows it | `warningsOf()` |
| An answer that brings a new plan | Counts from 1 again; the old steps lose their numbers and read "Trước đó" | `planOf()` |
| Safety stop | The first button is the call, with the number that the gate's own text names; none if it names none | `Critical` |
| Technician | One card: why, support, the sheet, the hotline as a button. On a phone, sending comes before the sheet | `Handoff`, `.lead` |
| Writing after the end | The same session goes on (agent-design.md rows 23–24). Not after a safety stop | `follow()` |

## Add a screen

1. Wrap it in `<Shell>`, and put the content in `<div className="page">` with a `.page-head` that holds the only `h1`.
2. Build it from `ui.tsx`. If a part is missing and two screens need it, add it there with its styles in `ui.css`. Styles for one screen go in `app.css`.
3. Cover the four states: loading, empty, error, content.
4. Put API enum labels in `lib/labels.ts`. A raw enum value must never reach the page.
5. Check it at 360, 768 and 1440 px, light and dark, with the keyboard only, and with reduced motion.

Breakpoints: 56 rem (the sidebar becomes a drawer, the head of a session a bar), 40 rem (phone).

## Accessibility: WCAG 2.2 AA

- Text 4.5:1; edges of controls 3:1; touch targets 44 px; links in text at least 24 px.
- Focus is always visible. Closing a dialog or source card returns focus to what opened it.
- New replies are announced politely; safety messages with `role="alert"`.
- Motion explains a change, once, in under half a second. It stops when the system asks for reduced motion.

## Motion

| When | What moves |
|---|---|
| The answer is being prepared | Light runs over the words; each stage replaces the last one; the dial turns |
| The appliance works again | The ring closes, then the check is drawn |
| Text is copied | The copy icon becomes a check for two seconds |
| Sign-in is refused | The message shakes once |
| A menu, a toast | Grows out of its button, or rises; leaves the same way |
| A finished step | Opens to its own height |
| A page has loaded | Its content fades in where the skeleton was |

A safety stop never moves. We left out effects that say nothing here: tilt, confetti, gooey shapes, card stacks.

## Words

- Vietnamese, plain, short: "Chưa hết lỗi", not "Trạng thái: thất bại". Sentence case.
- Say what happened and what to do next. An error never blames the user.
- Safety texts belong to the backend's Safety Gate. The UI may split them into lines but must not rewrite them.

## Do not

- add gradients (the fade under the head and over the message box is the exception), glass, glow, coloured side stripes, or cards inside cards
- tint a button or card to make it friendlier, or give a device its own colour
- repeat a fact in two marks (a number in a circle beside "Bước 2/4" and a progress bar)
- add a button that does nothing, or a number the API did not send
- write a colour, shadow or duration outside `tokens.css`
- make a safety message smaller, foldable or dismissible
