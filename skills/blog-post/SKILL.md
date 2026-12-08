---
name: blog-post
description: "Produces one blog post from material collection through deployment verification in a single cycle, to a \"living blog\" standard built on real screenshots, verbatim reviews, and an author interview: logged-in page capture, masking of sensitive information, a fixed callout palette, diagrams baked to images, a mechanical gate script, a separate-context review agent, and live verification after deployment. Use for \"write a blog post\", \"publish a post on this topic\", \"put this on the blog\". Unattended scheduled posts for holidays and weekends follow section 9; announcement posts published by the day after a product launch follow section 10. Topics that arrive without a verdict go to blog-topic-judge first."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# blog-post - producing a blog post

Takes one promoted topic and finishes **material collection -> writing -> images -> verification -> deployment -> live check -> commit**.

## Configure before first use

This skill describes the procedure. The scripts it calls live in **your blog repository**, not in this skill folder. Build or map each one before relying on the gates. Where a check is described in detail below, that description is the specification for your script.

| Placeholder | What it must do |
|---|---|
| `<BLOG_REPO>` | Your blog repository. Posts live in, for example, `src/content/blog/<slug>.md`; images in `public/blog-assets/<slug>/`. |
| `<BLOG_URL>` | Your live site, for example `https://example.com`. |
| `<PURPOSE_DOC>` | Optional. The document that states the blog's purpose (shared with blog-topic-judge). |
| `<CHECK_POST>` | Gate script: `<CHECK_POST> <slug>` prints PASS/FAIL for the visual gate, callout whitelist, style rules, opening structure, image specs (section 5 and 7). |
| `<SHRINK_IMAGES>` | Resizes images wider than 1200px, quantizes PNGs, recompresses JPEGs (section 3). |
| `<RENDER_COVER>` | Renders `assets/covers/<slug>.html` to a 1200x630 `cover.png` with headless Chrome and checks dimensions (section 3-1). |
| `<RENDER_DIAGRAMS>` | Renders `assets/diagrams/<slug>/<name>.html` to `diagram-<name>.png` (section 4). |
| `<MASK_CAPTURE>` | Optional helper for blur, crop, and band masking of screenshots (section 2). |
| `<PREVIEW>` | Builds a self-contained HTML preview of one post (CSS and images inlined) for the author to open (section 2). |
| `<BUILD>` / `<DEPLOY>` | Your site build and deploy commands, for example `npx astro build` and your host's deploy CLI. |
| `<REQUEST_INDEXING>` | Optional. Requests indexing of a new URL in your search console. |
| `<KEYWORD_SIGNAL>` | Optional. Prints search volume for title candidates (section 3-2). |
| `<REVIEWER_AGENT>` | A separate-context review agent that checks a post before publishing and never edits it (section 6-2). |
| `<CTA_TYPES>` | Your CTA destinations and which tags get which CTA (shared with blog-topic-judge axis 3). |
| Brand | Your brand name and copyright line for covers and diagrams. |

## Premises

- Every topic gets a verdict from `blog-topic-judge` first. A topic without one goes there before anything else.
- **Posts about a product announcement aim to publish the morning after the announcement.** An announcement post is one whose subject is the official launch or public announcement of a product, model, or feature, published by the next day. Anything later follows the normal procedure. Announcement posts skip author confirmation (3-2, 4-2) by default but keep the mechanical gate and review. See section 10.

## Core principle - a living blog

**Screenshots, real photos, and real reviews matter most.** Material that makes the reader feel "this is a place that actually operates" is the backbone of the post.

1. **Real evidence first**: if the subject has a real page (a course page, a homepage, a community), include a screenshot. Real captures come before concept illustrations.
2. **Reviews are verbatim only**: quote only text you confirmed in a file or on a page. Never reconstruct a review from memory or summary.
3. **Numbers become diagrams**: number stories such as funnels and trends are drawn, not bulleted (section 4).

## Procedure

### 1. Collect material

- **Look for what the author already wrote first.** Before writing, search your project folders for drafts and measurement notes on the topic, for example:
  ```bash
  ls <PROJECTS_DIR>/*/docs/blog-drafts/ 2>/dev/null
  grep -rl "<topic keyword>" <PROJECTS_DIR>/*/docs 2>/dev/null | head
  ```
  If a draft exists, **it is the primary material.** Merge it rather than writing anew. The author's own measurements and judgments are in it.
- Scan local material (retrospectives, curated documents, saved reviews) first; go to the web only if it is not enough.
- **Logos, diagrams, and pictures: more is better.** For every product, company, and concept in the post, see whether a logo or picture can go with it.
  1. Search your local asset library first, and use only assets whose license allows it (CC0, or distributed by the trademark owner).
  2. If nothing is there, search the web for official brand resources (press kit, brand assets) or openly licensed sources. Credit a source in the figcaption only when the license requires it (official brand logos need no credit). If showing a third-party brand conflicts with your rules, use a concept icon instead.
  3. Add newly downloaded logos to your library so the next post finds them.
- **Capture logged-in pages with a logged-in browser tool.** Patterns that work:
  - Finish multi-step actions (clicking tabs, expanding "more", scrolling) inside one automation call; tabs die with the session.
  - Save long scripts to a `.js` file and pass the file.
  - Click "more" to expand collapsed text before the screenshot. If coordinates are unclear, scroll one screen at a time, take several shots, and pick later.
  - If names need blurring, save their bounding boxes as JSON at capture time (screenshot px = CSS px x 2 on retina).

### 2. Anonymize personal information (required gate)

- **Text quotes**: partially mask real names and nicknames (for example `Jane Doe -> J*** D*e`, `lulu -> lu**`). Public instructors and brands keep their real names.
- **Screenshots**: blur author names and profile photos (for example PIL `GaussianBlur(18)`). Crop out the top navigation (your own profile photo).
- Where many names are hard to blur (a wall of comments), replace the screenshot with masked text quotes.

#### Screens with sensitive information - mask them, do not throw them away

Use `<MASK_CAPTURE>` for blur, crop, and band compositing if you have it.

**Real screenshots are this blog's core material. Do not discard them as "too sensitive".** Mask and use them.

| Type | Handling |
|---|---|
| Credential values (client ID, API key, token, secret) | Mask completely with `GaussianBlur(14-18)`. For secrets, **if the value is visible at all, do not use the capture**, masked or not |
| Account email, service account address, project number | Blur |
| Your own instance domain | Keep it if its form matters for teaching, otherwise blur. If kept, say in the caption that it is an example |
| Headers showing another company's brand | Crop out |

- If there are more than five blur regions, **crop to the needed area first**, then blur. Scattering blurs over a wide screen misses some.
- After processing, **open the PNG and check it with your own eyes.** Do not trust coordinates alone.
- **Final author confirmation before publishing is required**: show the processed images and get "OK to publish" before deploying. Never deploy a post with sensitive screens without that confirmation.

#### Confirmation previews must be readable

**The default is HTML.** Image fragments cannot show the post as it will be deployed. The author opens a link, scrolls, and zooms.

```bash
<BUILD>
<PREVIEW> <slug>      # self-contained HTML with CSS and images inlined
```

When you need image fragments (to ask about one part), follow the same rules:

- **Never send the whole page as one image.** Long posts reach a 1:7 aspect ratio, and when a viewer shrinks it, body text becomes 1-2px. The problem is the shrinking, not the render.
- Cut into roughly 900x1350 (about 1:1.5) pieces overlapping 60px so sentences are not cut.
- **Open one piece yourself before sending.**

### 3. Image specs

- Location: `public/blog-assets/<slug>/`. File names in kebab-case.
- **Always run `<SHRINK_IMAGES> <slug>`.** Resize anything wider than 1200 to 1200 (LANCZOS), quantize PNGs to 256 colors, re-save JPEGs at quality 82. Aim for 300KB or less per image; `<CHECK_POST>` fails images wider than 1200 or larger than 400KB. After resizing, open one slide-like image to confirm the text is still readable.
- Insert with `<figure>` + `<img width height loading="lazy">` + `<figcaption>`. Alt text describes the content as a sentence and explains how the picture relates to the text; place pictures next to the paragraph they belong to. Missing or empty alt fails the gate.
- **Center images by default.** Let the layout center `figure img` with a width and height cap; do not adjust alignment or size in the post. Only dense diagrams use a full-width class.

### 3-1. Cover image - required for every post

- Every post gets a 1200x630 title-card cover. Source HTML: `assets/covers/<slug>.html` with a shared cover stylesheet.
- Render with `<RENDER_COVER> <slug>` -> `public/blog-assets/<slug>/cover.png`, dimensions checked.
- Composition: eyebrow with your blog name + the title (2 lines, key phrase in the accent color) + your domain at top right + a visual (the post's representative real image, or HTML elements such as a chip grid).
- **Three cover rules (break them and the list shows what looks like a broken image)**
  1. **Nothing cut off at the bottom.** Everything fits inside 630px. A "peeking panel" that overflows the canvas reads as a cropped picture at thumbnail size.
  2. **Vertically centered.** Only the eyebrow and brand are pinned to the top; the title-plus-visual block is centered.
  3. **Readable at 176px.** Do not shrink a detailed capture as is; frame only the key area large (`object-fit: cover; object-position: top`).
- **If the post's subject is a product, service, or company, put its logo on the cover.** Logos read before text in thumbnails. Follow the brand guidelines (no stretching, no recoloring). Every thumbnail candidate needs the logo. Concept posts without a single subject are exempt.
- After rendering, **open the PNG and check the three rules by eye.** A dimension check cannot catch cropping.
- Set `cover: /blog-assets/<slug>/cover.png` and `coverAlt` in frontmatter for list thumbnails and the OG image.
- **Do not render the cover at the top of the post body** (it contains the title and duplicates the h1).

### 3-2. Plan confirmation gate - 5 items, author confirmation required

Before writing, present **all five items at once** and get confirmation. The session does not decide alone. Timing: after the author interview (4-2), before writing (5), because interview answers change the outline and reader definition.

| # | Item | Format | What it fixes |
|---|---|---|---|
| 1 | **Title** | 3 candidates in a table + a keyword volume column + 1 recommendation | frontmatter `title` |
| 2 | **One-line summary** | 1-2 candidates: what the reader gets from this post in one sentence | The first TL;DR callout |
| 3 | **Target reader** | One sentence: who reads it in what situation | frontmatter `audience` |
| 4 | **Outline** | Numbered h2 draft (4-7) + one line per section on material and callouts. **A tool comparison post must have a "which to choose in which situation" section** (section 5) | Body table of contents and h2 skeleton |
| 5 | **Thumbnail** | 2-3 rendered cover PNGs + one line on how they differ | frontmatter `cover`, `coverAlt` |

- Bundle the five items in **one message**. Asking one at a time adds round trips, and the author cannot judge an outline from a title alone.
- Apply the author's edits **exactly as given**. If a section is removed or reordered, write with that skeleton.
- Do not start writing without confirmation. If one item has no answer, ask that one again and fix the rest.

#### Title candidate rules

- If search is the blog's top channel, put the term people search for in the first 40 characters.
- Three candidates, each with a one-line reason (search intent, naming the reader, length). Mark one recommendation.
- For posts about turning something on or setting it up, make one candidate "How to use <product>". Products launched within the last 4 weeks keep their name in the title even if measured volume is zero.
- **Add a keyword volume column** with `<KEYWORD_SIGNAL> "candidate 1" "candidate 2" ...`. Keywords that measure zero go into tags, not the title.
- **Check Google page one for the recommended title's main query** and read it with blog-topic-judge axis 6. Add one line under the title table. Skip if it was already measured at judgment time.

#### Title form (weak evidence; keyword data wins when they conflict)

1. **End with a noun phrase**, not a full sentence ("Comparing 7 ways to make 5 slides", not "I tried making 5 slides 7 ways").
2. **Put the search keyword first.** Which word is the keyword comes from the keyword data; this rule only moves it forward, within the first 40 characters.
3. **Length is a reference line, not a cap.** When long, cut the description and keep the keyword.

Do not force colon structures, numbered-list titles, or exclamation marks.

#### Thumbnail candidate rules

- Render 2-3 covers with the recommended title, send them, and say in one line each how they differ. Use readable previews (no single full-page image).
- If the author picks a different title, re-render the cover with that title and re-check the three cover rules by eye. The re-render needs no second confirmation.
- Fix `title`, `cover`, and `audience` only after the author chooses.

### 4. Diagrams (number stories)

#### Graphs from official references must be visualized

A post citing a paper, official document, or statistic shows its key numbers **as a graph too**. That gains credibility (the source is visible) and readability (numbers read as sizes).

1. **Insert the original figure only when the license allows it** (CC BY, CC0 and so on), with source and license in the figcaption.
2. **For sources that forbid reuse** (such as CC BY-NC-ND), do not copy the original chart. **Extract the numbers (facts) and redraw them as your own HTML/SVG graph.** Data itself is not copyrighted. Caption: "Reconstructed from the numbers in Table/Figure N of the paper" + the original link.
3. Bar lengths are proportional to actual values (honest width). No raster images; **inline SVG**. Minimum chart spec: a headline claim plus a unit subtitle, a zero baseline, light gridlines, value labels in ink color, and a bottom "Source: author, journal volume (year), Table N" row. Plain div-width bars read as AI-generated.
4. Confirm the license before publishing.

**Pick the format first**

| Condition | Format |
|---|---|
| Mostly text boxes and arrows (flows, comparisons, steps, verdicts) | **Diagram image**: write `assets/diagrams/<slug>/<name>.html` and bake it with `<RENDER_DIAGRAMS> <slug>` to `public/blog-assets/<slug>/diagram-<name>.png`. Insert as `<figure class="diagram">` |
| Pictures, photos, tool screens, curved graphs | Image |

- **A diagram must read without explanation.** If it needs a "how to read this" note, redraw it: write the question or conclusion as a sentence in the diagram, and write the verdict in each box.
- **Mobile spec.** Canvas 1080x1350 (portrait), text 32px or larger, key sentences 40px or larger, so it reads when shrunk to a quarter on a phone.
- Put the title and your copyright credit inside the image (images travel alone). No pill badges. Use your design tokens for fonts and colors.
- After rendering, open the PNG and confirm nothing is cut off. Copy every sentence of the diagram into the alt text (crawlers and screen readers cannot read text in images).
- **Text inside tables and diagrams is in note form**, ending in noun phrases ("write code, test" rather than "I write the code and test it"). Full sentences belong in the body, callouts, and figcaptions; sentences in narrow boxes make text run vertically and break the diagram.
- **Infrastructure diagrams with large service logos** go to a dedicated architecture-diagram skill (this pack includes `architecture-drawio-diagram`), not text-box diagrams.
- **Keep horizontal chains to 4 boxes.** At a 600px body width, 5 or more boxes drop below 100px each and words stack one letter per line. Above 5 steps, switch to a vertical list or keep only gates and branches.

### 4-2. Author interview - required gate before writing

What keeps this blog from reading as "written by AI" is not the prose style but **whether the body contains judgments a human actually made**. Those judgments cannot be invented; they come from the author.

**After material collection and before writing, ask these.** Then go to the plan confirmation gate (3-2). Ask as numbered questions in the body, rephrased into concrete questions derived from the topic. Generic questions like "how was it?" get no answer.

| # | What you get | Question frame | Where it goes |
|---|---|---|---|
| 1 | **Sticking point** | "Doing this yourself, which part took the longest?" | Author's view / common pitfall callout |
| 2 | **Changed judgment** | "Name one thing that changed from what you first thought." | Author's view |
| 3 | **Warning** | "Is there something you would tell readers not to do?" | Common pitfall |
| 4 | **Interpreting numbers** | "How do you read this number (319 people, 4.9 stars, and so on)?" | Author's view (next to the diagram) |
| 5 | **Recommendation by situation** (tool comparisons only) | "What do you recommend to which reader situation? Whom do you not recommend it to?" Show candidate situations in a table first and ask only for the blanks | Situation table + author's view |

- Polish the wording of answers only; **do not change the judgment.** Do not invent evaluations the answers do not contain.
- **Leave out callouts for unanswered items.** Filling the gap with AI sentences defeats the gate.
- Do not commit the raw interview answers; they live on only as reflected in the body.

### 5. Writing

- Format: TL;DR callout (first blockquote) -> body -> tables (listed information) -> review quotes -> paragraph leading to the CTA.
- **Review quotes are Markdown blockquotes**; only the first blockquote is the TL;DR. After a quote, add the source type and masked name, for example `(course review, J*** D*e)`.
- Style: follow your style guide. (The author's bans em dashes, en dashes, and middle dots.)
- **No abstract phrasing.** Avoid figurative summary sentences ("standing in different places, the two talks painted the same picture"). Say in plain words what differed and what was the same ("two different talks, the same message"). Sentences whose subject is a picture, a place, a landscape, or a texture are the warning sign.
- **Author comment callout label: "Author's view".**
- **Opening = reader + table of contents.** Put the reader in one sentence in frontmatter `audience` (the layout renders it under the title). After the one-line summary, put a table of contents. Readers check "is this for me" and "what is in it" first.
- **Closing = CTA.** The frontmatter `cta` renders as a card at the end. No product CTAs inside the body.
- **Numbered headings and table of contents.** Number `##` headings (`1.`, `2.`) and, after the terms callout (or after the one-line summary if there is none), add `**Contents**` with a numbered list linking **h2 only**. Anchors follow your framework's automatic id rule; check them against the built HTML.
- **No picture subtitles.** A figcaption says only what to look at in that picture.
- **No production notes in captions.** Where a file came from, what you masked, and how you captured it are the writer's work log, not reader information. Pictures with nothing particular to look at (such as logos) get no caption. The only exception is a credit an open license requires.
- **Independence**: a post must be complete for readers who do not know your course or book. Do not mention internal course structure or lean on internal course facts. Define the expected reader and the problem in the post's own words at the start.
- **When you mention a book, paper, article, or course, link it.** Make the title an inline link: publisher page or official site for books, DOI for papers, the original URL for articles. Link only URLs you **confirmed exist**; leave unconfirmed items unlinked and mark them "unconfirmed" in the publishing report.
- **Remove assets you no longer run.** Do not carry over a study group, newsletter, or channel that no longer exists.
- **Limit quotation blocks in a foreign language to 2.** Explain official documentation in the reader's language with an inline link; keep foreign-language quotation blocks only for text actually visible in a screenshot the reader can compare.

#### Concept ("what is") posts are written at a middle-school level

Concept posts are for people meeting the word for the first time, not for implementers.

| Leave out | Examples |
|---|---|
| Algorithm and standard names | SHA-256, bcrypt, Argon2, JWT, OAuth 2.0, TLS |
| Cryptography or internal mechanics | Salting and hashing, token signature verification, hash collisions |
| Developer-tool exercises | Pasting code into a browser console, terminal commands |
| Code blocks | Any language. If a concept post needs code, the topic is wrong |

**Write instead**: **why** it is needed, **what you gain** by using it, **what you lose** without it, and so **when** to use it. A concept post gives judgment criteria, not build instructions.

- Implementation, tool comparison, and algorithm choice belong to guide posts. When a sentence starts heading there, **link out inline and stop.**
- Litmus test: "Would an eighth grader understand this paragraph?" If a new unknown word is needed, first ask whether the post really needs it.

#### Callout palette - use only these

Callouts go into the Markdown as **raw HTML** styled by your post layout.

| Block | How to write it | Render |
|---|---|---|
| One-line summary | The **first** blockquote (`> **One-line summary**: ...`) | Gray callout, lightbulb icon |
| **Terms** | `<aside class="callout terms" data-icon="📖"><span class="callout-label">Terms in this post</span><dl><dt>term</dt><dd>meaning</dd></dl></aside>` | White callout, terms in accent color |
| Real quote (reviews, comments) | blockquote + `(course review, J*** D*e)` | Gray callout, speech icon |
| **Author's view** | `<aside class="callout author" data-icon="✍️"><span class="callout-label">Author's view</span><p>...</p></aside>` | Blue-tint callout |
| Common pitfall | Same form, `data-icon="⚠️"`, label `Common pitfall` | Gray callout |
| Completion check | Same form, `data-icon="✅"`, label `Check that this works` | Gray callout |
| Key summary | Same form, `data-icon="📌"`, label `Summary` | Gray callout |
| **Related asset link** | `<aside class="callout link" data-icon="🔗"><a href="...">title</a> what it is in one sentence</aside>` | Thin one-line style (smaller than the CTA card) |
| Sections | `##` / `###` | h2 / h3 |
| Real capture | `<figure><img width height loading="lazy"><figcaption>` | Centered caption |

- **Only these eight icons** (✍️ ⚠️ ✅ 📌 💬 💡 📖 🔗). More turns the palette into an emoji grab bag. The gate script checks the whitelist.
- **If technical terms appear, put the terms callout near the top**, right after the one-line summary and before the terms first appear (required for guide and concept posts, optional for insight posts). Spell out abbreviations and add a plain explanation, for example `RLS (Row Level Security)`: "row-level lock; rules for who can see each row of a table". More than three terms means the post is too hard; cut terms or split the topic.
- **No explanation callouts on diagrams.** Point out what to see in a screenshot with one figcaption line or a body sentence.
- Put author comments **in the middle of the flow**. Gathered at the end, they read like reviews and do not feel checked.

#### Visual gate - a script does the counting

```bash
<CHECK_POST> <slug>
```

| Item | Minimum | Why |
|---|---|---|
| `<figure>` (captures, diagrams) | 2 | Floor so the post is not all text |
| Markdown table | 1 | Listed information goes in tables |
| Author's view callout | 2 | Trace of human review |
| Other callouts (pitfall, check, summary) | 1 | Judgment and warning |
| blockquote | 1 | One-line summary |
| Longest run of prose | 6 paragraphs or fewer | Beyond that, break it with tables, diagrams, or callouts |

Zero author comments and zero callouts is, in numbers, what "it reads like AI wrote it" means.

#### Skeleton gate by category

The counts above can pass while **a section that does not belong to that post type** breaks the post. So the gate also checks by `category`:

| `category` | Skeleton | Required (FAIL if missing) | Banned (FAIL if present) |
|---|---|---|---|
| `concept` | Why needed -> what you gain -> what you lose -> when to use | At least one summary callout | Algorithm or standard proper names / code blocks / "N steps" h2 |
| `guide` | Procedure and completion checks | A completion-check callout, or an h2 like "check that this works" | (none) |
| `insight` | Measurement and judgment | At least 2 blockquote blocks (at least one real quote besides the summary) | (none) |

- Banned names for concept posts: `SHA-*`, `bcrypt`, `Argon2`, `scrypt`, `PBKDF2`, `HMAC`, `JWT`, `OAuth 2.0`, `TLS`, `AES`, `RSA`. Plain words (hash, salt, encryption) and bare `OAuth` are allowed.
- Apply new rules to older posts as WARN, not FAIL.
- Judgment calls (is this a console exercise or just an explanation, did the concept post stop where it should hand off to a guide) belong to the review agent, not the script.

#### Tool comparison posts require a "which to choose in which situation" section

A post comparing two or more tools or services puts **what it recommends for each reader situation** in its own section.

| Item | Rule |
|---|---|
| Section title | The h2 contains a word such as "situation", "who", "choose", or "recommend" (for example `## 2. Which to choose in which situation`) |
| Position | Right after the product introduction, near the front. Later sections (price, permissions, reviews) read as evidence for the recommendation |
| Form | **A flowchart image**, not a table. "Yes" goes right to a recommendation, "no" goes down to the next question, and the bottom box holds the recommendation when everything is "no" |
| Content | Questions describe the reader's situation as statements ("I already pay for a Pro plan"). Recommendation boxes: one line on what to pick + one line on why. Include "don't bother" situations as boxes too. At most 5 questions; put extras as bullets under the picture |
| Production | Draw `assets/diagrams/<slug>/choose.html` and bake it with `<RENDER_DIAGRAMS> <slug> choose`. Insert as `<figure class="diagram">` with the whole flow in the alt text |
| One-line summary | Must say whom it recommends what |
| Basis | Recommendations are the author's judgment, from interview question 5. Where there is no answer, include only situations that split on official facts. The session never invents recommendations |

- Follow your design system's typography for the flowchart: few sizes (for example 64/40/32), two weights (400 and 700), three text colors, tinted recommendation boxes. No filled boxes, no heavy weights. Check: `grep -o 'font-size:[0-9]*px\|font-weight:[0-9]*' <diagram.html> | sort | uniq -c` shows 3 sizes and 2 weights.
- Do not repeat the flowchart's content as a table.

#### Real material gate - many renders read as AI

**Every post must have screenshots or real browser screens.** Insight posts need real photos too. The more rendered tables and diagrams, the more the post reads as AI-written and the less convincing it is.

| Item | Criterion | Verdict |
|---|---|---|
| Real captures and photos (`src="/blog-assets/"`) | guide and concept: 1 or more; insight: 2 or more | FAIL |
| Diagram-to-capture ratio | More diagrams than real images | WARN |

- The `<figure>` minimum of 2 counts diagrams too, so this gate separates the two.
- The ratio is WARN because some posts are diagram-led; a person decides. But ask once: "is there a diagram that could be a real screen instead?"

#### Write short - notes instead of prose, explanations in 2 lines

**Do not write as prose what can be listed.** Use bullets and numbered lists as much as possible. Explanations attached to tables and author's view callouts end in **about 2 lines**.

| Item | Criterion | Verdict |
|---|---|---|
| Author's view callout body | 160 characters or fewer (about 2 lines at body width) | FAIL |
| Prose paragraph right before or after a table | 160 characters or fewer | WARN |
| Bullet and numbered lists | 2 or more | WARN |

- Length is the body character count without tags and labels. 160 is an estimate of 2 lines at body width; tune it to your layout and your language.
- If it gets long, do not add callouts: split into notes or move to a table.

#### Always write "the current version" - no revision history in the body

When you revise a published post, **do not write in the body what an earlier version said.** Readers never saw it. "When I first published this...", "Correction:", "I retract..." are the writer's circumstances, not reader information.

| Do not write | Write instead |
|---|---|
| "The first version called this GPT image generation, which was inaccurate" | "Lumping it together as GPT image generation is wrong" |
| "When I first published this I wrote X -> that was wrong" | "By the scorecard alone the two tiers were equal. Until the outputs sat side by side" |

**One exception**: when the change itself is the subject, such as why an experiment's scoring changed. Even then, write it in **work order**, not publication time ("with the first scorecard..., so I added axes").

An `updatedDate` frontmatter field marks updates. Raise it only for substantive changes (facts, procedures, numbers, sections), not for typos, link addresses, labels, or image compression. Search engines treat changing only the date to look fresh as a warning sign.

### 6. CTA and UTM

- CTAs go only in the frontmatter `cta` array (no duplicate links in the body). Types come from `<CTA_TYPES>`.
- Product CTAs only on posts with your product tag; other posts get the relationship CTA (blog-topic-judge axis 3).
- Add UTM parameters by your UTM rules only for destinations with your own analytics.

### 6-0. Public asset links - include them when they exist

If an automation, script, operations document, or diagram in the post **already exists in a public repository or on a public site, link it at that point in the body.** Readers get an original to follow, and trust flows between sites.

- Before drafting, scan your public repositories' trees for directories that match the post's examples. Link **deep, to the directory or document**, not the repository root.
- Never link private repositories or local paths.
- **Your own related assets (other posts, videos, public repositories) must be in the body**, either as an inline link or a related-asset callout. No bare "see GitHub" lines.

### 6-1. Links pointing to the blog

- Links you post on your own channels (social posts, video descriptions, QR codes, course materials) use registered UTM links so you can measure each channel.
- Places that are not your channels (DMs, personal shares) get the plain post URL.
- Create a link at the moment you attach it; do not pre-build per-channel UTM tables in the publishing report.

### 6-2. Review - run it in a separate context

```
Agent(subagent_type: "<REVIEWER_AGENT>", prompt: "<slug> prepublication review")
```

- **Pass only posts whose mechanical gate is PASS.** Sending a FAIL wastes the agent on recounting.
- The session that ran this skill does not review its own post. You cannot see the defects in your own writing.
- The agent reviews only and never edits. Go back to writing until critical findings reach zero.

### 6-3. Parallel writing (several posts at once)

When one session produces several posts, split writing across subagents (a cheaper model is fine for writing).

- **The main thread finishes all captures first, one after another.** A logged-in browser shares one user session; parallel captures steal each other's tabs.
- **Hand over raw measurement records only. The main thread does not summarize or infer.** Inferred facts in a brief ("the first deploy also returned 200" when no record says so) become critical review findings.
- Subagents do not touch shared files (layout, content config, cover stylesheet, scripts); they report what needs fixing.
- Run the review per post in parallel, and send fixes back to the agent that wrote that post.

### 7. Publishing gate (all must pass to finish)

If the plan confirmation (3-2) was not done, do it before getting here. If the published h2 skeleton differs from the confirmed outline, state the difference in the publishing report.

```bash
<SHRINK_IMAGES> <slug>                 # width 1200, compression (idempotent)
<CHECK_POST> <slug>                    # PASS
# If the post has sensitive screens, stop here and get image confirmation first
<BUILD>                                # succeeds and the post is in the output
<DEPLOY>
curl -sf <BLOG_URL>/blog/<slug>/       # 200 + grep a key phrase
curl -s <BLOG_URL>/sitemap.xml | grep <slug>    # listed
<REQUEST_INDEXING> <slug>              # optional
# curl 200 for each image, CTA links present
git add ... && git commit              # last
```

If you deploy by pushing (CI), run indexing only after CI finishes and the live URL returns 200.

**Mobile measurement gate** (required when a publish touches layout). Measure, do not calculate, whether elements overflow the post card at a narrow viewport. Set a real 375px viewport (for example Playwright's resize), then:

```js
// Detect elements sticking out of the card. Must be an empty array
const art = document.querySelector('article').getBoundingClientRect();
[...document.querySelectorAll('article input, article textarea, article button, article img, article table')]
  .filter(el => el.getBoundingClientRect().right > art.right + 1)
  .map(el => el.id || el.tagName);
```

- **Use the right tool for mobile checks**: headless Chrome with `--window-size=375` computes a wider layout and only crops the capture, so a fine page looks cut off. Use a real viewport and check `document.scrollWidth <= innerWidth`.
- A grid row without `min-width` can push an input 70px outside the card; giving `min-width: 0` only to flex children still lets the parent row grow to max-content.
- **Scoped-CSS media query trap** (Astro and similar): media queries may not get the scope attribute and lose on specificity to scoped base rules. After changing CSS, check the applied value with `getComputedStyle` in the built output.

### 8. Measurement after publishing

- Append the publish time and slug to your measurement baseline file.
- **Re-read search console at D+7** (impressions, indexing). Search console lags about 3 days, so zero right after publishing tells you nothing.
- **Check Google ranking 2-4 weeks after publishing.** Rankings before 2 weeks have not settled; do not judge on them.
- **Link to the post from your own channels.** Put the original link in repurposed versions (social posts and so on) only after the live URL returns 200 (scheduled posts are 404 until they go live). Community shares go in the report as a to-do for the author.
- Look at engagement time too: reach and reading are different metrics. Put what the reader gets within the first 3 paragraphs.

### 9. Unattended scheduled posts for holidays

A standing job so posts that build trust and brand go out even on days the author does not work. It is not fully automatic: on a working day, the session picks topics, writes the posts, gets them through review, and schedules them. If search is the top channel, pick topics by numbers.

Decide whether there are empty days with a command, not memory. Configure a `<HOLIDAY_QUEUE>` script that lists weekends and public holidays in the next 14 days with the posts scheduled for each, and exits 1 if any day is empty. Count only posts committed to the main branch.

#### 9-1. When and how many

- Schedule on Fridays and the day before public holidays.
- Cover every weekend day and public holiday until the next working day, one post per day.
- Read public holidays from an official holiday calendar for your country, not memory. Observances that are not days off do not count.
- One post takes material checks, writing, and review round trips, so for breaks longer than 3 days, start earlier in the week.

#### 9-2. Topic selection in 9 steps

**Do not pick by gut feeling.** Numbers from different search engines are different values; never mix them in one column.

| # | Step | Source | Verdict |
|---|---|---|---|
| 1 | Collect candidates | Search console report for 28 days, your latest SEO notes, your social posts from the last 4 weeks, official announcements from the last 2 weeks | Queries with impressions but no post, topics the author wrote about, new products |
| 2 | Trend | A trends tool, last 4 weeks vs the 4 before | Both down -> drop. Both up -> prioritize |
| 3 | Google volume | A keyword volume tool (monthly, your country) | Latest month and 6-month shape. Batch the main term and variants (how to use, meaning, best, other spellings) in one request |
| 4 | Second engine volume (optional) | Your market's other search engine | A separate column next to Google |
| 5 | Competition | Top 10 for the main query (top 2-3 candidates only) | Record the page one makeup; read it with blog-topic-judge axis 6 |
| 6 | Existing impressions | Step 1 report | Existing impressions are a plus. Same intent as a published post -> retitle that post instead |
| 7 | Material | Your published social posts, approved drafts, published blog posts | File paths and at least 2 quotable sentences the author actually wrote. Without them, or for subjects the author never used, drop it regardless of numbers |
| 8 | Verdict | blog-topic-judge, 6 axes | Promote, or promote after rework with the condition resolved |
| 9 | Dates | Mix discovery (search), trust (the author's own numbers and criteria), and conversion (a buyer's next question) | Put the fastest-rising topic on the first day |

- Keep API keys out of files and output.
- Know your tools' cost model (for example, per-request pricing regardless of keyword count means batching) and their limits (monthly values often lag a month; use step 2 for recent direction).
- Record the results in one planning document: per candidate, monthly volume, 6-month shape, trends, page one makeup, impressions, material paths, measurement date, and cost.

#### 9-3. Unattended conditions: what replaces the missing person

| Original gate | In unattended publishing |
|---|---|
| 4-2 author interview | Skipped. Posts the author actually wrote stand in (see the source table below) |
| 3-2 plan confirmation | The planning document (9-2 results + per post: 3 title candidates with numbers, one-line summary, reader, h2 outline, capture list) stands in. The session confirms its recommendation |
| 2 author confirmation of sensitive screens | No one to confirm. **Never use screens showing credential values (keys, tokens, secrets) or personal documents in unattended posts, even masked.** Topics that need them wait for a day the author is present. Screens that only need masking (account email, names) may be used after you open the masked PNG and check it; list them separately in the 9-6 message so the author sees them first |
| 7 manual deploy, live 200, indexing | Skipped. After the push the check is inverted: "404 and not in the sitemap" (9-5). Going live and indexing happen in 9-7 |

First-person rules

- Author's view callouts and "I" sentences come **only from posts the author actually wrote**. Polish the wording only; do not change the judgment.
- Keep a **source table** per post in the planning document: file path, quoted sentence, where it is used. The review agent checks against it.
- **Never write classifications, tables, or experiences the agent constructed as "I" sentences.** Write session-made summaries without a subject ("in summary", "according to the official documentation").
- Leave empty any author's view slot the sources cannot fill. If the 2-callout minimum cannot be met, that topic cannot go out unattended.
- Tables that evaluate other people's repositories and products by name carry only facts (license, last update), each confirmed in the original file. Good/bad evaluations appear only with an author sentence.
- No comparisons with things the author never used, no client names or unpublished numbers.

#### 9-4. Production and review

1. One writing agent per post. Brief it with the planning document path, the source table, this section, and section 5. The main session does not summarize (6-3).
2. **Only one agent captures at a time** with the logged-in browser. For several posts, finish captures in sequence, then write in parallel.
3. `<SHRINK_IMAGES> <slug>` then `<CHECK_POST> <slug>` PASS.
4. Call the review agent and **say it is an unattended post**:
   ```
   Agent(subagent_type: "<REVIEWER_AGENT>", prompt: "<slug> prepublication review. Unattended post (no author interview or plan confirmation). Planning document and source table: <path>. Check that first-person sentences and author's view callouts appear in the author's originals in the source table, that no agent-made classification or experience is written in the first person, and that evaluations of others' products are facts confirmed in the originals")
   ```
5. Send it back to its writer until critical findings reach zero. **Never schedule a post with critical findings left.** Leave that day empty and report it. An empty day is cheaper than a wrong post.
6. Pass every review finding, critical or not, on to the author.

#### 9-5. Scheduling

Schedule with frontmatter and a push. This assumes your build excludes posts whose `pubDate` is after today (in your time zone) and that CI rebuilds main every day shortly after midnight.

1. Set `pubDate` to the publish date and `draft: false`. `draft: true` is a hold, not a schedule.
2. Confirm the post appears in a preview build that treats the publish date as today (for example an environment variable your post filter reads), generate the preview, then **rebuild without that override** so a future-dated build is never deployed.
3. Commit and push to main. The main session pushes. If CI's gate fails, deployment stops; fix it the same day, or the scheduled build will be blocked by the same gate.
4. After CI deploys, confirm the post is still hidden:
   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' <BLOG_URL>/blog/<slug>/   # must be 404
   sm="$(curl -s <BLOG_URL>/sitemap.xml)"; case "$sm" in *"<slug>"*) echo "FAIL in sitemap";; *) echo "OK not in sitemap";; esac
   <HOLIDAY_QUEUE>                                                     # the slug fills that date
   ```
   A 200 means `pubDate` is today or earlier, or a date-override build was deployed. Fix it immediately.

#### 9-6. Report to the author: no questions, previews only

- Do not wait for approval. For each scheduled post, send a **preview link**, **title**, and **publish date** in one table, plus remaining non-critical findings and any empty days.
- Take down only the posts the author says to remove, by switching them to `draft: true` and pushing, even after they went live (the next build drops them).
- If the author asks for edits, edit and push again before the scheduled build.

#### 9-7. After going live

- The scheduled build publishes the post; if you have an automatic indexing job, it requests indexing.
- **Add internal links from other posts only after the target is live.** Earlier links are 404s. Posts in the same break do not link forward to later ones; record the links to add in the planning document and add them on the next working day.
- If a scheduled build fails or its gate blocks a post, nothing goes out that day. Have a check that a post dated today returns 200 after the build window, rebuild once if not, and alert you if it is still missing.
- Section 8 measurement applies from the publish date.

### 10. Announcement posts (default: no author confirmation)

Announcement posts (defined in Premises) go out without author review by default. The author's view minimum is 0, and the post carries no "written by an agent" label. In exchange, never pretend to experiences the author did not have: fill the post only with the official announcement's facts and their interpretation.

| Original gate | In announcement posts |
|---|---|
| 4-2 interview, 3-2 plan confirmation, 2 sensitive screen confirmation | Skipped; replaced as in the 9-3 table. A short planning document; the session confirms its recommendation |
| 2 author's view callouts | **Minimum 0.** Mark `kind: announcement` in frontmatter so `<CHECK_POST>` lowers only that minimum. Figures, tables, other callouts, and cover rules stay |
| Author voice | **No first-person experience claims** ("I tried it", "I paid for it", "when I used it"). An author's view callout may appear only with an author original in the source table (9-3). Write session interpretation without a subject ("according to the announcement", "in summary") |
| 7 gate script, 6-2 review agent | **Kept.** Use the announcement prompt below. Posts with critical findings do not go out |

Frontmatter

- Add `kind: announcement`. Choose `category` separately by content (`guide` or `insight`).
- Set `pubDate` to today in your time zone and `draft: false`; the push publishes it immediately.

Review prompt (use instead of 9-4 step 4)

```
Agent(subagent_type: "<REVIEWER_AGENT>", prompt: "<slug> prepublication review. Announcement post, no author confirmation (no interview or plan confirmation). Planning document: <path>. Check that no first-person experience claims (tried it, paid for it, when I used it) appear in the body or callouts, that factual claims are confirmed by the official announcement, that interpretation is not stated as fact, and that evaluations of others' products are confirmed facts. If there is an author's view callout, check it against the author's original in the source table")
```

- **Going live.** After review passes, commit and push to main. After CI and deployment, run the live 200, sitemap, and indexing checks from section 7.
- **Report.** As in 9-6: no questions; preview link, title, publish time, and remaining non-critical findings in one table.
- **Two lines for a human.** At the top of the report, write the `title` and `description` exactly as they appear in search results, so the author checks the facts in those two lines after publishing. If they ask for a fix, fix and push without raising `updatedDate`.

## Out of scope

- Topic judgment (blog-topic-judge), bulk migration of old posts, unconfirmed factual claims (such as future course dates), inline product links in the body.
- Link work such as disavowing spam backlinks or buying backlinks. Search engines say most sites do not need disavow (only after or before a manual action) and spam links are neutralized automatically. Grow links through your own channels (section 8).
