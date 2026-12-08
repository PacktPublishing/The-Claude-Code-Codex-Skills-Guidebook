---
name: blog-topic-judge
description: "Judges blog topics for one blog with a fixed purpose. Given one topic, it scores reader fit, cluster fit, conversion path, format, reuse, and search demand with page-one competition, then returns promote / promote-after-rework / reject with reasons and one rework proposal. Use for \"should I write this on the blog?\", \"judge this blog topic\", \"is this worth a post?\", or when deciding whether a video script, session notes, or study notes should become a blog post. Does not write the post; this skill only judges."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
---

# blog-topic-judge - judging blog topics

A skill that decides which topics become posts on your blog. The blog's purpose is fixed (a "learning space" blog is the position most at risk of becoming a grab bag), so every incoming topic is checked against that purpose. Preventing the grab bag is the reason this skill exists.

## Configure before first use

Every `<...>` value below comes from the author's blog. Replace all of them before the first judgment.

| Item | What to fill in |
|---|---|
| `<BLOG_PURPOSE_DOC>` | Optional. A document that states your blog's purpose. Read it when a judgment is borderline. |
| `<READER_PERSONA>` | Who reads the blog (the author's: non-developer office workers learning AI automation, no-code first). |
| `<PRODUCTS>` | What a reader can convert to (the author's: a book, an online course, a 6-week challenge, a consulting page). |
| `<SERVICE_PAGE>` | The main conversion destination, for example `/consulting/`. |
| `<COMMUNITY_LINK>` | A relationship CTA for posts unrelated to your products (for example a community chat). |
| `<PRODUCT_TAG>` | The tag whose posts get product CTAs (the author's: `n8n`). |
| `<SIGNAL_COMMAND>` | Optional. A command that prints measured engagement for a topic on another channel (views, shares). Without it, ask the user for numbers. |
| Search tools | A keyword volume tool, a way to read the top 10 Google results, and your search console. Optional: a second search engine that matters in your market. |
| UTM scheme | Your UTM convention, for example `?utm_source=<site>&utm_medium=blog&utm_campaign=<post-slug>&utm_content=<slot>`. |

## Premise of every judgment - the blog's purpose

1. **First priority: a trust asset with your readers.** The reader is `<READER_PERSONA>`. They learn, build trust, and convert to `<PRODUCTS>`. The blog is the top of that funnel.
2. **The blog is justified by direct conversion revenue alone.** Unmeasured side effects ("a reader recommends us to their company") are not grounds for a judgment.
3. **Archiving videos and study notes is a topic pipeline, not the purpose.** "I did it / I learned it" alone is not a reason to publish. A topic becomes a post only when it fits a cell of the reader journey.
4. **Do not bulk-migrate posts from an old blog.** What an old blog proves is usually the search power of a format (lists, recommendations), not its subject. Reuse the format on your current subject.

## Input

One topic: a one-line summary, a video script, session work notes, or an existing post. With several topics, judge each independently (so leniency on one does not spread to another).

## Six axes

Evaluate each axis in order and leave a one-line reason per axis.

### 1. Reader fit - can `<READER_PERSONA>` follow it?

- If advanced tool terms are left as they are, **require rework**: when worktrees, hooks, MCP server setup, subagent orchestration, or CLI flags are assumed in the body, beginners and intermediates leave. Then the question is not "reject" but **whether the concept can be translated into the reader's language**: if translatable, promote after rework; if the essence stays advanced after translation, reject.
- Litmus test: "Would someone who just built their first workflow read the first two paragraphs and feel it is about them?"

### 2. Cluster fit - which cell of the learning journey does it fit?

Learning journey (search journey) table of contents: **understand -> explore -> compare -> recommend**

| Cell | Reader's question | Example posts |
|---|---|---|
| Understand | "What is this? Why do I need it?" | Concept explanations, intro guides |
| Explore | "What do I start with, and how?" | Follow-along tutorials, building a first automation |
| Compare | "Tool A vs B, what is different?" | Tool and method comparisons |
| Recommend | "Which one should I pick?" | Book, course, and tool recommendation lists |

- **If it fits no cell, reject.** This is the key anti-grab-bag gate. "Good content, what a waste" is not a reason. If it is a waste, keep it as material for another channel (axis 5).
- Do not force a fit: a topic that only fits after changing the angle is "promote after rework", and the angle goes into the proposal.

### 3. Conversion path - what does the end-of-post CTA lead to naturally?

- **The end point is `<SERVICE_PAGE>`.** First ask whether `<SERVICE_PAGE>` answers the next question of a practitioner or buyer who finished the post.
- Every post needs exactly one CTA. **Branch other CTAs by tag:**
  - **`<PRODUCT_TAG>` posts**: one of `<PRODUCTS>`. Product CTAs go only on these posts.
  - **Other posts**: `<COMMUNITY_LINK>`, a relationship CTA. A product CTA on an unrelated post feels unnatural and costs trust.
- A trust asset is an asset only if it has a conversion path.
- What "naturally" means: does the CTA answer the next question of a reader who read to the end? (A practitioner finishing a how-to -> "how do I apply this to my team's work?" -> `<SERVICE_PAGE>`. A buyer reading a concept post -> "where does my company start?" -> a `<SERVICE_PAGE>` inquiry. A reader finishing a tutorial -> "how do I learn more?" -> a product.)
- A topic that leads to no CTA is a reject signal (the trap of building trust with no funnel).
- Add UTM parameters following your UTM scheme, only for destinations with your own analytics. Marketplace links usually cannot carry UTM; say honestly that you cannot measure them.

### 4. Format - which of the three?

In priority order: (1) **follow-along tutorial or real use case** (reproducible) (2) **list or recommendation** (a format proven to win search) (3) **review or results** (social proof from learners)

- A format that fits none of these (essay, pure opinion, work log) needs rework or is rejected.
- Common elements: TL;DR, comparison tables, numbers, cited sources (elements LLM answer engines favor).

#### 4-1. Material reality - is there material to pass the visual gate?

If your writing pipeline has a quantitative visual gate (the author's: **2 screenshots or diagrams + 1 table + 2 author comments + 1 callout**), a topic that cannot produce that material will stall in production even if promoted. So check it at judgment time.

| Material | How to get it | If missing |
|---|---|---|
| 2 real screenshots | Real pages and tool screens (use a logged-in browser tool if needed) | Can a diagram replace it? If neither, rework |
| 1 table | Comparison, list, numbers | A topic with nothing to list needs a format review |
| 2 author judgments | **Interview the author** | If the author has not done it firsthand, no judgment comes out -> **rework or reject** |

- **The last row matters most.** A topic the author has not tried (only read or heard about) cannot produce author comments, and that is where this blog's difference lives. Promote such topics only conditionally, with "try it yourself first" as a prerequisite.

### 5. Reuse - can it spin off to other channels?

- Bonus if it can become a video script or a short social post. A topic pipeline is efficient when it runs both ways.
- **Measured response is the top bonus**: a topic already validated on another channel (share rate, views, comments) gets the highest priority within the promote pool. Measurement beats estimated appeal.
- This axis **cannot change the verdict**. Even with high reuse or measured response, if axis 1, 2, or 3 fails, reject. It only sets priority among promoted topics.

#### Pull signals with a command (no estimates)

```bash
<SIGNAL_COMMAND> "keyword"     # engagement of that topic on another channel
```

#### Channel distinction - do not use measured response as the start order as is

A social-channel signal measures virality. If the blog's bottleneck is search, that ranking is not the start order. Before ordering, confirm:

1. Which channel does this metric come from?
2. What is the blog's current bottleneck (your latest measurement)?

When the viral signal and search intent diverge, follow **the currently measured bottleneck**. In the author's first application, a topic with clear search intent beat the top social share rate because organic search sessions were zero at the time.

Also: a group comparison may reflect the kind of topic rather than a word in it. Without a control group (same content with and without the mention), **do not claim causation.**

### 6. Search demand and page-one competition - do people search for it, and is there room on page one?

If search is the blog's top channel, measure this on every judgment. Do not fill it from memory or gut feeling.

**Measure:** monthly search volume (and on a second engine if it matters in your market), the 4-week trend direction, the makeup of Google page one for the main query, and existing impressions in your search console. If you judge several topics, batch keyword volume lookups into one request when your tool charges per request.

**Reading page one**

| Page one makeup (top 10) | Reading |
|---|---|
| Only official docs, product sites, big media or portals | Hard to enter. Check variants of the same term (how to, meaning, comparison, local spelling) |
| Personal blogs mixed in | Room to enter |
| Your own post is already there with the same intent | Retitle the existing post instead of writing a new one |

**Mixing it into the verdict**

- No fixed threshold. Record the numbers with the measurement date and compare candidates in the same round. Set a threshold only after you have enough ranking data for your own posts.
- **For start order, axis 6 comes before axis 5.** Within the promote pool, start with topics that have large search volume and room on page one. This is the "channel distinction" rule above, in numbers.
- **Axis 6 alone never lifts a topic that fails axes 1-3.** High volume outside your readership or outside every cell is still a reject. A subject the author has not used fails 4-1 (author judgment).
- If the main term and its variants measure zero everywhere, promote after rework: the rework is changing the angle to terms people search for. Exclude products launched within the last 4 weeks from this rule.

## Verdict rules

| Verdict | Condition |
|---|---|
| **Promote** | Axes 1-4 all pass; writing can start as is |
| **Promote after rework** | Axis 2 (cluster) fits, but axis 1 (reader language) or axis 4 (format) needs work, or axis 6 measured zero demand and the angle must move to searched terms; only when a concrete rework direction can be given |
| **Reject** | Axis 2 fails (fits no cell), or axis 3 fails (leads to no CTA), or the essence stays outside the readership even after rework |

- Rejection is not failure; it prevented a grab bag. On rejection, say in one line where the topic should go (video, social post, research notes, or shelve it).
- If an old-blog post comes in: do not approve bulk migration. Promote only posts that fit a cluster, on the condition "rework for this year + add a link to the updated version on the original post".

## Output format

ALWAYS answer in this structure:

```markdown
## Verdict: [Promote | Promote after rework | Reject]

| Axis | Rating | One-line reason |
|---|---|---|
| 1. Reader fit | pass / warn / fail | ... |
| 2. Cluster fit | (understand/explore/compare/recommend, or "none") | ... |
| 3. Conversion path | (service page / which product / community, or "none") | ... |
| 4. Format | (tutorial / list-recommendation / review-results, or "n/a") | ... |
| 4-1. Material reality | (n screenshots / table possible / author judgment possible or not) | ... |
| 5. Reuse | (spin-off channels, or "low") | ... |
| 6. Search demand and page one | (monthly volume n / trend up or down / page one: official-big only, personal posts mixed, ours already there / measured on date) | ... |

**Overall reasoning**: 2-4 sentences. Name the axis that decided the verdict.

**Rework proposal** (only for promote after rework, exactly 1):
- Title: (a title that matches the reader's search query or question)
- Structure: (section skeleton, 3-6 lines)
- CTA: (which destination + a slot example)

**Alternative destination** (only on rejection): one line.
```

- Give **only one** proposal. Do not list several and push the decision onto the user.
- On a borderline case, choose **the strict side**, not the lenient one. The biggest risk for this blog is not having no posts; it is becoming a grab bag.
