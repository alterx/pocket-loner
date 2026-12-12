# The story engine's words

Everything the story engine says — scene callbacks, what people say, how they talk, the readings after a roll —
comes from the JSON files in this folder. `build.py` merges them into the app, so editing a file and rebuilding is
all it takes to add more. Nothing here is needed at play time beyond what is built in: there is no AI in the app.

## Files

| File | What it holds |
|---|---|
| `core.en.json`, `core.es.json` | Words for every story, one file per language. |
| `<genre>.en.json`, `<genre>.es.json` | Extra words for one genre family, added on top of core. |
| `core.voices.json` | How people talk (styles, habits) and their secrets, English and Spanish side by side. |
| `<genre>.voices.json` | Extra secrets for one genre family. |
| `<pack>.en.json`, `<pack>.es.json` | Extra words for one pack (`western`, `cozy_fantasy`…), added on top of core and its family, plus its own table rows and lines for its named characters. |
| `<pack>.voices.json` | Extra secrets for one pack. |

Genre families (the pack's `family` in `build.py`): `sword` (fantasy), `stars` (science fiction, cyberpunk,
post-apocalypse), `dark` (horror, mystery), `pulp` (pulp, action, spy, crime, superheroes, western, pirates).

English and Spanish files are written separately, not translated line by line: each language can have more or
fewer entries, and its own phrasing. Only the `.voices.json` files are paired, because a person keeps the same
voice when you switch language.

## Language files

```json
{
  "symbols": { "arrive": ["is back", "turns up again"], "mood": ["out of breath", "{#mood2}"] },
  "hooks":   { "dramatic": ["{who} {#arrive}, {#mood}."], "quiet": ["News about {thread} reaches you."] },
  "lines":   { "about": ["{X}? I'd leave that alone, if I were you."] },
  "reads":   { "yes_and.find": ["You also find something useful: {item}"] },
  "twist":   ["It involves {x}."]
}
```

Every list is a pool. The engine deals from each pool like a deck: you see every entry before any comes back.
A template is only used when everything it names exists in the story (no `{foe}` until you have an enemy).

### Symbols: `{#name}`

`{#name}` is replaced by a random entry from `symbols.name`, and entries can contain more `{#...}`. Genre files add
entries to the same symbol names, so `{#mood}` in a horror story can come out as something horror-flavoured.
A genre file may also add its own symbols; prefix their names with the genre (`dark_omen`).

Shared symbol names, and what fits in them (keep entries short):

| Symbol | Fits | English | Spanish |
|---|---|---|---|
| `arrive` | 3rd person present verb phrase: turns up | is back, turns up again | ha vuelto, aparece de nuevo |
| `mood` | how someone looks, as a phrase after a comma | out of breath, with a fresh scar | sin aliento, con una cicatriz nueva |
| `wants` | 3rd person verb phrase: what they want from you | wants a word, needs a favour | quiere hablar contigo, necesita un favor |
| `offer` | noun phrase someone offers | a deal, a warning, a way in | un trato, una advertencia, una forma de entrar |
| `price` | noun phrase a thing costs | a favour later, your silence | un favor más adelante, tu silencio |
| `sign` | noun phrase: a trace or clue | a muddy footprint, a torn page | una huella de barro, una página arrancada |
| `danger` | noun phrase: a threat nearby | armed strangers, a weak floor | desconocidos armados, un suelo que cede |
| `when` | time phrase | at dusk, before dawn | al anochecer, antes del alba |
| `word` | how news is introduced; templates put a colon after it | Word is, They say | Corre la voz, Se dice |
| `feeling` | noun phrase: a mood in the air | unease, a festive air | inquietud, aire de fiesta |
| `saying` | a complete old saying, with final punctuation | Still water runs deep. | Del agua mansa líbrame Dios. |
| `oath` | a mild oath, as an interjection | By the seven hells, Stars above | Por los siete infiernos, Cielo santo |
| `weather` | a complete remark about the weather | Rain's coming, mark me. | Va a llover, ya verás. |
| `family` | a complete overshare about family | My sister would know. She knows everything. | Mi hermana lo sabría. Lo sabe todo. |
| `filler` | a short sentence a talker adds | Not that it matters. | No es que importe. |

### Slots: `{name}`

Filled from the story. Hooks may use:

| Slot | What it becomes |
|---|---|
| `{who}` | someone you have met (with memories or an attitude) |
| `{foe}` | an enemy you have met |
| `{ally}` | an ally |
| `{thread}` | an open thread, in quotes |
| `{place}` | a place you have been |
| `{lost}` | something you lost, no article ("torch"); write "your {lost}" / "tu {lost}" |
| `{faction}` | a faction whose clock has moved, with its article ("the Root Choir") |
| `{goal}` | that faction's goal, lower case; only together with `{faction}` |
| `{nemesis}` | your nemesis |
| `{hero}` | your character's name |
| `{trouble}` | a complication rolled from the pack's tables: long, so only at the end, after a colon |
| `{rumour}` | a quiet event rolled from the pack's tables: same rule |

Lines (what people say) use `{x}` and `{X}` (the topic, lower or capitalised first letter), `{o}` (another
person), `{hero}` and `{self}` (the speaker). The topic depends on the pool:

| Pool | `{x}` is | Pool | `{x}` is |
|---|---|---|---|
| `want` | what the speaker wants, lower case | `nemesis` | your nemesis |
| `thread` | an open thread, quoted | `rumour` | a quiet event from the tables |
| `other` | another person's name | `about` | whatever you asked about ("the chapel") |
| `place` | a place's name | `enemy`, `any` | nothing: a line that needs no topic |
| `ally` | nothing: a greeting said before the line, to someone they like | | |

Readings use one slot each: `{item}` (a found thing, with its article: "a rusty key"), `{gear}` (your own gear, no
article), `{who}`, `{faction}`, `{thread}`, `{cond}` (a condition, lower case: "hurt", "herido"), `{track}`
(one of your tracks, lower case), `{trouble}`. Keys:

- `yes_and.find {item}`, `yes_and.ally {who}`, `yes_and.secret {who}`, `yes_and.setback {faction}`,
  `yes_and.uncond {cond}`, `yes_and.lead {thread}`, `yes_and.adv`
- `yes_but.lose {gear}`, `yes_but.cond {cond}`, `yes_but.clock {faction}`, `yes_but.seen {who}`,
  `yes_but.track {track}`, `yes_but.promise`
- `no_but.notice {thread}`, `no_but.why`, `no_but.adv`, `no_but.help {who}`, `no_but.uncond {cond}`, `no_but.find {item}`
- `no_and.cond {cond}`, `no_and.lose {gear}`, `no_and.clock {faction}`, `no_and.turn {who}`, `no_and.trouble {trouble}`,
  `no_and.track {track}`

Each reading must say what it does in play: an `.adv` reading must mention advantage on the next roll, a `.track`
reading the −1, a `.promise` reading a promise (it opens a thread), and so on.

`twist` lines are added to a twist, about something already in the story: `{x}` is a person, a quoted thread or a
place.

### Writing rules

- **No pronouns or agreement for people.** Names can be anyone. Never "he", "she", "his"; in Spanish, never an
  adjective that agrees with `{who}` ("está furioso"). Use the name, "they" sparingly, or phrases like "con prisa".
- Hooks are one or two sentences, present tense, second person ("you"), ending with a full stop.
- Lines are things said out loud, in the first person, without quotation marks.
- Keep each entry under about 140 characters.
- Spanish uses «» for quotes inside lines, and ¿? ¡! as usual.

## Pack files

A pack file has the same pools as a genre file, plus two of its own:

```json
{
  "cast":   { "Sheriff Ada Crane": ["This town has one rule. I'm it.", "…"] },
  "tables": { "place": ["A saloon with the piano nailed shut"], "trouble": ["…"], "quiet": ["…"], "weather": ["…"] }
}
```

- `cast` keys are a character's name exactly as the pack has it, in that language (the Spanish pack may translate
  names: use the Spanish name in the `.es.json`). When you ask them what they say, their own lines come up often.
  Lines use the same slots as other lines.
- `tables` rows join the pack's own tables when scenes are built: `place` (where a scene happens, a short noun
  phrase), `trouble` (what goes wrong in a dramatic scene, one sentence), `quiet` (a calm event or discovery, one
  sentence), `weather` (air and weather, a short phrase). No slots in table rows.

The file name is the pack's key (the JSON file name in the packs folder).

## Voices file

```json
{
  "style":  [{"en": {"name": "nervous and quick", "pre": ["Look."], "post": ["Sorry. Sorry."]},
              "es": {"name": "nervioso y rápido", "pre": ["Mira."], "post": ["Perdona. Perdona."]}}],
  "habit":  [{"en": {"name": "never finishes a sentence", "mode": "cut", "pre": [], "post": []}, "es": {...}}],
  "secret": [{"en": "owes money to someone dangerous", "es": "debe dinero a alguien peligroso"}],
  "symbols": {"en": {"saying": ["..."]}, "es": {"saying": ["..."]}}
}
```

When someone speaks, their style and habit sometimes wrap the line: one `pre` sentence before it, or one `post`
sentence after it. Each entry is a complete sentence or interjection with its own punctuation (`"Look."`,
`"Heh."`, `"{self} has spoken."`), and can use `{hero}`, `{self}` and `{#symbols}`. `mode` is optional:
`cut` breaks the line off with "…", `ask` turns it into a question back at you.

The order of `style`, `habit` and `secret` matters: a person stores the position, so only add to the end.
A secret reads after the person's name: "Reeve Hollin *owes money to someone dangerous*".

## Your own

In the app, **Your tables** can feed the engine too: choose *Scene callbacks* or *Things people say*, and write rows
with the same slots (`{who}`, `{thread}`, `{place}`, `{x}`...). Those rows join the pools for your stories.
