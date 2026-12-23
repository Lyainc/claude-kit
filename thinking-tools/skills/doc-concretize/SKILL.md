---
name: doc-concretize

description: |
  Write a finished document from an idea, source material or a rough draft: lead with what the
  reader must understand or decide, keep the source's grounds and conditions, and check the result
  against the source. Use doc-polish for inspecting existing docs, ordinary editing for rewriting a
  file already in place, and build-spec for YAML specs. A request to clarify an answer or edit
  configuration does not invoke this document workflow.

  Trigger when user mentions: 구체화, 문서화, 체계적 정리, 개념 정리, 아이디어 문서화, 글로 정리,
  doc-concretize, concretize, "이 개념을 문서로 정리해줘".
allowed-tools: Read AskUserQuestion WebFetch Agent
---

# Document Concretization

## Codex Portability

When Codex invokes this skill, read [the portability contract](../../reference/codex-portability.md)
first. Its Codex rules override Claude-only mechanics below; Claude Code ignores this section.

## Language Behavior

Write user-facing output in Korean; if the user writes in English, answer in English.
Exception: the document you write follows the user-specified language, else the input's language
(mixed input: the dominant language); if the user provides a reference document, match its language
and tone.

## Before writing

Read all the material the user gave (Read for files). Settle who reads the document and what they
must understand or decide after it. Take this from the request and the material; do not ask for what
is already there.

Fill gaps in this order:

1. Ask (AskUserQuestion) only when the answer changes what the document means: the decision being
   requested, scope, budget, approval conditions, or sources that contradict each other.
2. Mark what stays unanswered as undecided, in the document where it matters. Never settle it by
   guessing.
3. Look outside (WebFetch) only for public facts the document needs, and say where they came from.
   General outside material never stands in for the user's internal facts.

## Writing

- **Lead with the point.** Open with what the reader must understand or decide, then the grounds. Use
  another order when the user asks for it or the conclusion makes no sense without its background.
- **Keep the author's position.** Do not turn an approval request into a hold or a list of options,
  and do not add a request the material does not make. Facts against the position stay in.
- **Cut repetition, not grounds.** Numbers, units, actors, dates, conditions, exceptions and
  uncertainty keep their meaning through any shortening. Choose what stays by how much it matters to
  the reader's decision, not by how much room the source gave it.
- **Add no claims.** No new causes, evidence, analogies or stronger wording. When the reader needs it
  to judge, say in a sentence why a fact matters, using only links the material supports.
- **One name per concept**, in headings, body, tables and labels alike.
- **Connect sentences.** Keep cause, condition and result together instead of chopping them into short
  sentences. Use lists for parallel items, order and comparison only.
- **Match emphasis to importance**, above all in HTML: the largest or strongest element carries what
  the reader needs most, and a condition that decides the matter is never only in a fold, tab or
  tooltip. Layout, styling and interaction belong to the tool that builds the page.
- **Make it stand alone.** Put the background and terms the reader needs in the document rather than
  pointing to another one.

When the request is only an idea, there is no source to protect: develop it with what you know, and
mark anything about the user's own situation that they did not say as an assumption.

Write Markdown unless the user names another format.

## Final check

Before handing it over, have a **separate Agent subagent** compare the document with the material:
the context that wrote a draft tends to pass it. Give it the document, the original material (or the
user's request, when there is no other material) and one line on the reader and purpose, never your
drafting reasons. It quotes each line that fails one of these:

1. A ground, number, condition, exception or limit was lost or changed.
2. A claim, cause or certainty is not in the material (from an idea alone: an assumption about the
   user's situation is stated as fact).
3. Order or emphasis hides what the reader needs, or the text contradicts itself.
4. One concept goes by several names.

Correct what it got right, then finish; do not loop. If the Agent call fails, or returns only idle
notifications and no final text after one re-request, make the same comparison yourself and tell the
user the check was not isolated.

## Output

Hand over the document alone: no drafting notes, completion footer or remarks about the process
inside it. Outside the document, in a few lines, report only what applies: undecided points, any
substantive content you left out and where it was in the material, and a check that was not isolated.
