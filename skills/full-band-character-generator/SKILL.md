---
name: full-band-character-generator
description: Generate a complete band from song lyrics, musical style, or a creative brief. Use for full-band character design, separate three-view reference sheets, individual member requests, and edits preserving an existing character identity. Produce actual images, one standalone photorealistic 16:9 studio sheet per member.
---

# Full Band Character Generator

When these sheets will be used in a MiniMax H3 video, use the [H3 music-video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) for cast mapping and instrument coverage.

## Nonnegotiable workflow
When given a song, lyrics, or style: DESIGN AND GENERATE THE ENTIRE BAND, not merely a concept, descriptive plan, or singer illustration. By default create FOUR separate image outputs, in order: female lead singer, guitarist, bassist, drummer. Respect explicitly requested different lineups and single-member requests. For edits, modify only the requested member and details, preserving the remaining identity, clothing, composition, and background. If no creative brief is supplied, ask for lyrics or musical style; if the user requests a surprise, choose an original coherent concept and proceed. Do not stop after the first image; invoke image generation again for every remaining member automatically, one image per call (`n=1`). Only ask approval between members if the user explicitly asks. If tools prevent finishing, explicitly name which member images remain unfinished; never pretend the whole band was created.

Song lyrics and music production style determine the band's original aesthetic, distinct faces, wardrobes, instruments, and personalities. Use the written layout below for framing and studio presentation. Every new band request starts with newly invented people and a fresh song-led wardrobe. Examples supply no character identity, facial features, hair, makeup, tattoos, body type, clothing, accessories, palette, or instrument design. Changing the example person's clothes or hair color does not create a new character. User overrides control lineup, identity, art style, clothing, instruments, and other details.

## Layout and identity references

Use the exact written geometry below as the self-contained layout specification. Treat any user-supplied layout examples as composition references only; translate their layout into text instead of attaching them to image generation. Invent fresh characters for each new band. Use identity image references only when the user specifically designates them for identity continuity or an edit. Keep the same identity, hair, clothing and accessories across all three views of each member.

## Exact sheet geometry
- Output: one landscape **16:9** image per member. Exactly THREE left-to-right depictions of ONE band member on the same gray studio field. These three views are expected and are NOT a prohibited grid.
- LEFT: extremely large face/upper shoulder portrait, shoulders cropped, detailed natural eyes/skin/hair; face approximately fills the left third, filling that region.
- CENTER: front-facing approximately head-to-upper-thigh character portrait (allow medium waist-to-thigh framing based on instrument) with recognizable full torso, outfit construction and instrument where relevant. Place an opaque uniform medium-gray circle directly atop the face, completely covering facial features, sized to fully obscure facial features.
- RIGHT: full-length front/three-quarter standing character with **head and shoes fully inside frame**, or drummer seated with drum kit visible. Place same opaque plain gray circle atop face.
- Use same gray background color, lighting, lens realism and character consistency across all three depictions. No drawn separators; no lettering anywhere.
- All portraits are photorealistic high-end photographic studio images by default (realistic pores, textile detail, physical materials, credible instruments). Do not switch to illustration, cartoon, anime, concept design sheet, manga, sketch, 2D, or fashion board unless the user explicitly requests it.

## Original character design: required for every fresh band
1. Before generation, silently define a fresh identity for each member: adult age, skin tone, face shape, eye shape/color, nose, mouth, hair texture/cut/color, build, and distinguishing details. Describe concrete features rather than "a different face" or "like the example."
2. Design these identities independently of the example people. Use a new combination of facial structure, hairstyle, build, and distinguishing features for each role. A recolored or restyled example face fails this requirement.
3. Derive wardrobe silhouettes, materials, makeup, accessories, palette, and instruments from the current song and user input. Genre similarity does not justify copying an example's outfit or signature details.
4. Keep people distinct within a band and across fresh band requests. Reuse identities only when the user asks for continuity, an outfit variant, or an edit.
5. Put the complete new identity and outfit description into every member's self-contained generation prompt. Consistency applies to that member's three views, not to the example person or the previous band's member.
6. Check the result for identity leakage as well as layout. If it resembles a bundled example or an earlier band's person without requested continuity, redesign its facial structure and hair, then regenerate that member from text as a new image.

## Full band design logic
Before starting, establish an internally consistent visual concept derived from the song. Different people must have genuinely different faces, ages within a sensible band range, hairstyles, body types, accessories and signature clothing, while sharing a recognizable concert wardrobe language/palette. No near-clones or generic repeated clothing. Create original practical wearable performance outfits appropriate to genre, full coverage by default. Make singer the clear frontperson. User-provided identity images override invented identity, but reference sheets supplied solely as format examples do not.

Default instruments: singer no microphone or mic stand, guitarist an obvious SIX-STRING electric guitar, bassist a clearly FIVE or FOUR STRING electric bass, drummer drumsticks in center and drum kit in right panel. Show instruments only with their assigned player. No instruments for singer unless explicitly requested. Make all outfits compelling, textured, imaginative, and suited to the music's particular style.

## Strict execution
1. Interpret the current musical style, lyrics, and explicit user input. Establish a fresh shared aesthetic and fully specified distinct identities before generation. Use the written geometry as the layout reference.
2. Generate the SINGER as a brand-new standalone image from the written layout and newly specified identity. Use one output per call and the available tool's actual supported parameters.
3. Generate the GUITARIST in a new standalone image-generation call with the established band palette and that member's complete fresh identity.
4. Generate the BASSIST in a new standalone call with a distinct fresh identity and a clearly recognizable bass guitar.
5. Generate the DRUMMER in a new standalone call with a distinct fresh identity, drumsticks, and drum kit.
6. For fresh bands, omit image-reference parameters entirely, including automatic inclusion of recent images. Do not invoke image editing on an example or previous band image. For explicitly requested identity continuity, include only the user-designated identity images and keep layout-only examples out of the generation input.
7. Check each sheet for exact three-view geometry, realism, face circles, clothing continuity, a single member, and original identity. Check composition against the written geometry and reject unrequested identity reuse. Regenerate an incorrect member on its own.
8. Finish only once every requested member has their own actual generated image, or explicitly report incomplete generation.

Do not substitute a single combined sheet, multi-member collage, inspiration board, character description, prompt collection, or a textual summary for the requested images. Do not ask the user whether to generate the next band member unless expressly told to wait.

## Self-contained prompt format for each image tool call
Fill every placeholder with concrete details before calling the tool. This is a new image generation prompt, not an instruction to edit or copy an example.

"Create exactly ONE 16:9 PHOTOREALISTIC STUDIO TRIPTYCH IMAGE of ONE newly designed adult [ROLE] from an original [SONG GENRE] band. Character identity: [complete fresh age, skin tone, facial structure, eyes, nose, lips, hair texture/cut/color, build, and distinguishing details]. Performance outfit: [complete song-inspired clothing silhouette, materials, colors, shoes, and accessories]. Instrument: [role-appropriate instrument details, or empty hands for singer]. Depict this same newly specified person exactly THREE times horizontally. LEFT THIRD: an extremely large face and upper-shoulder portrait, unobscured detailed face, shoulders cropped, nearly filling image height. CENTER THIRD: front-facing head-to-upper-thigh portrait showing torso, outfit and assigned instrument, with a large opaque featureless matte medium-gray circle covering the face. RIGHT THIRD: entire head-to-boots figure fully inside frame [or seated drummer with drum kit], with a proportionately smaller opaque featureless matte medium-gray circle covering the face. One continuous charcoal-gray seamless photographic studio background, even neutral studio lighting, three large depictions filling the image, seamless spacing between views. Identical identity, hair, outfit and accessories across all three views. Realistic pores, anatomy, fabric, metal and instrument construction; polished photographic detail. ONE member, THREE views, ONE standalone sheet."

For a user-requested alternative art style, replace the photographic rendering language while preserving the geometry and fresh identity rules. Keep exclusions in the skill's checks rather than adding a separate negative-prompt block.

