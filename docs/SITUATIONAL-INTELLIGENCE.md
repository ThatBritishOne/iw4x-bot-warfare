# Situational intelligence and named personalities

Fairness and skill awareness default to on; the remaining situational settings are experimental and default to off. They are available to all standalone installations, regardless of which server administration tool you use.

## Configuration

Use [situational.example.cfg](../config/situational.example.cfg) as a list of settings to merge.
Do not overwrite an existing config. Enable at map start, one feature at a time
for diagnosis, then together on a test instance.

| Setting | Requires | Behaviour when enabled |
| --- | --- | --- |
| bots_personality_named | bots_personality | Name-to-profile assignment loaded at map init |
| bots_air_shelter | normal movement | Skill/perk/personality-weighted shelter search |
| bots_streak_preserve | bots_personality for movement modifiers; bots_combat_retreat for retreat | Skill 4+ and 6+ lifetime kills increase caution |
| bots_streak_priority | bots_human_perception | Skill 5+ mildly favours visible 12+ streak threats when choosing a new target |
| bots_human_fairness | bots_human_perception | Additional ground-combat sight, smoke and legacy targeting restrictions |
| bots_skill_awareness | bots_human_perception | Skill-dependent cone, range, attention, reactions, memory, hearing and radar |
| bots_telemetry_context | bots_telemetry | Independent human context stream, at most one record per human per second |

### Named personalities

Copy `scriptdata/bot_personalities.example.csv` to
`scriptdata/bot_personalities.csv` in userraw. Replace example names with exact
in-game names (including any real clan tags or colour codes that are part of
the name; the matching is case-insensitive). One row per name, no header,
no quotes, commas or leading/trailing whitespace. Existing profile names:
balanced, aggressive, defensive, tactical, objective, support, opportunist.
Aliases rush/rusher, defender and flanker map to existing profiles, not new
specialised profiles. First valid duplicate wins; invalid rows are ignored;
at most 256 rows plus an optional final blank line. Unassigned bots retain
the normal random/persistent personality selection. Requires map reload.

### Air and streaks

The air detection recognises available engine state for hostile AC-130,
chopper gunner/helicopter and Harrier entities where ownership/team is
available. Other variants, including Pave Low and automatic attack
helicopter, are not independently confirmed; unknown state fails closed.
No aircraft position is used. Shelter is an overhead trace at a candidate
waypoint, not proof of safety against explosives. Search uses nearest node
and up to the existing performance candidate limit of adjacent nodes, with
cooldown and shared tactical budget. No distant shelter is guaranteed.
An air threat transition may interrupt a normal roaming path, but scripted
objectives and movement locks take precedence. Cold-Blooded reduces shelter
probability but does not grant invulnerability. Base shelter chance per
decision is 5 + skill * 12 percent before threat/perk/personality modifiers.

Streaks count consecutive valid player kills from the existing callback and
reset on death/spawn. This is an approximation of visible killfeed knowledge,
not the engine's reward streak (which can differ with streak rewards,
hardline, custom rules or callbacks). Higher-skilled bots may camp more,
sprint less and retreat at higher health. Valid visible high-streak enemies
get a bounded distance-ranking preference, not new target information.
An already valid target is not forcibly replaced. No hidden enemy coordinates
are used for this priority modifier.

### Fairness and skill

The new fairness switch adds fresh smoke/LOS checks before infantry aiming,
removes the close-distance smoke bypass, prevents script-player targeting
from bypassing the normal scan, disables automatic hidden killer revenge,
uses coarse radar and hearing notices instead of exact enemy movement goals,
limits automated C4 detonation to a currently visible target, and disables
engine-assisted scripted melee angles. The normal melee button remains.
Killstreak placement uses recent observed positions rather than scanning
hidden enemies; remote gunner loops do not fire merely because a stale
target object exists. Existing remote vehicle camera logic, objective
information, public teammate position knowledge and non-player equipment
targeting remain game-specific. This is a source audit and an experimental
mitigation, not a guarantee against all perceptual leaks or map-specific
foliage/trace behaviour. The engine determines which materials obstruct sight.
No game engine or assets are modified.

Skill awareness uses a persistent 500 ms attention roll (rather than a new
random roll every target scan), adds reaction delay and narrows the visual
cone/range for lower skills, shortens memory, varies peripheral notices and
hearing, and throttles radar checks. Radar uses the existing UAV/counter-UAV,
EMP, Scrambler, Hardcore and perk checks. Unsuppressed shots contribute a
coarse snapshot of where the shot occurred, rather than the shooter's
subsequent live location. Actual minimap rendering is not available from
GSC and radar timing is approximate.

For the developer-only collection and validation workflow, see the [source documentation](https://github.com/ThatBritishOne/iw4x-bot-warfare/blob/improvements/bot-warfare-modernisation/tools/telemetry/PHASE12.md).
