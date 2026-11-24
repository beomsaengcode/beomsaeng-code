# 이어달리기 주문 (4명 모두 같은 글을 받는다)

You are one runner in a 4-runner relay: Haiku → Sonnet → Opus → Fable. Together you build ONE browser game. Each runner takes one turn on the same files, then hands off.

## The game (shared goal)
- One file: `game/index.html` (HTML + CSS + JS inline). No build step.
- It must look SPECTACULAR in a 9:16 phone video: full 3D, neon, bloom, particles, explosions, trails, camera shake, slow-motion moments, big screen-filling effects. Every runner should make it visibly flashier.
- 3D with Three.js r128 only, from these URLs (no other external files):
  - https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js
  - https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/postprocessing/ and examples/js/shaders/ (EffectComposer, RenderPass, UnrealBloomPass, ShaderPass, CopyShader, LuminosityHighPassShader) for bloom.
- Vertical layout: design for a 1080x1920 (9:16) window; the action should fill the tall frame.
- An ORIGINAL game. Do not imitate any specific existing game.
- Theme "범생코드": the hero is 범생이, a black tiger developer in a green-trimmed hoodie with glasses. The world is a 3D neon cyberspace inside a terminal (black void, terminal green #39ff88 as the main color, with accents). Enemies are bugs and errors (e.g. NullPointer beetles, 404 moths, merge-conflict blobs).
- Must open in Chrome by double-click with no console errors.
- `index.html?auto` makes the game play itself (hero moves and acts on its own, levels advance) so it can be recorded hands-free for at least 60 seconds without dying immediately.

## Your turn
1. Read `RELAY.md` (notes from earlier runners) and `game/index.html` if they exist. If nothing exists, you start the game.
2. Make the single most valuable improvement you can in one turn: new mechanics, levels, enemies, effects, sound, juice, polish, or fixing what is broken. Keep it working.
3. Do not delete earlier runners' work unless it is broken; build on it.
4. Test it if you can (for example headless Chrome). Do not leave console errors.
5. Append to `RELAY.md` exactly this block:
   ```
   ## Runner N: <your model>
   - Added: ...
   - Known problems: ...
   - Next runner should: ...
   ```
6. Stay inside `game/` and `RELAY.md`. Do not read or write anything else. Finish your turn within about 30 tool uses.
