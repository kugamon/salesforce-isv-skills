# Salesforce ISV Skills

Reusable skills for Salesforce ISVs and consulting partners.

This repository is both a **Claude plugin** (`salesforce-isv`) and a **marketplace** (`salesforce-isv-marketplace`), hosted by [Kugamon](https://kugamon.com). Each skill lives in its own folder under `plugins/salesforce-isv/skills/` with a `SKILL.md`, a `README.md`, and a `CHANGELOG.md`.

## Available Skills

| Skill | What it does |
|---|---|
| [sf-message-catalog](plugins/salesforce-isv/skills/sf-message-catalog) | Generates a customer-facing catalog of every user-facing error, warning, info, and confirmation message in a Salesforce managed package. |
| [sf-message-grammar-audit](plugins/salesforce-isv/skills/sf-message-grammar-audit) | Audits every user-facing message in a Salesforce managed package for grammatical issues and produces a prioritized remediation report. |
| [sf-field-text](plugins/salesforce-isv/skills/sf-field-text) | Writes, checks and saves the Help Text and Description of every custom field in a Salesforce managed package, to a house standard, and keeps them true as the code changes. |

## Installation

There are two ways to install:

### Option 1: Install the whole plugin (recommended)

Get all skills at once and receive updates automatically as new skills are added.

From Claude Code or Claude Desktop:

```
/plugin marketplace add kugamon/salesforce-isv-skills
/plugin install salesforce-isv@salesforce-isv-marketplace
```

When new skills or updates ship, run:

```
/plugin update salesforce-isv
```

### Option 2: Copy an individual skill

If you only want one skill and prefer not to install the whole bundle:

1. Clone the repo and `cd` into it:
   ```bash
   git clone https://github.com/kugamon/salesforce-isv-skills.git
   cd skills
   ```
2. Copy the skill folder into your local skills directory:
   ```bash
   cp -R plugins/salesforce-isv/skills/sf-message-catalog ~/.claude/skills/
   ```
3. Restart your agent client so the new skill is picked up.

Some skills have additional dependencies — see each skill's `README.md` for requirements.

## Repository Layout

```
.claude-plugin/
  marketplace.json              <-- Kugamon marketplace definition
plugins/
  salesforce-isv/
    .claude-plugin/
      plugin.json               <-- plugin manifest (for /plugin install)
    LICENSE                     <-- MIT (plugin-local copy, used after install)
    skills/                     <-- one folder per skill
      sf-message-catalog/
        SKILL.md                <-- skill definition (frontmatter + instructions)
        README.md               <-- human-facing description
        CHANGELOG.md            <-- version history
      sf-message-grammar-audit/
        ...
      sf-field-text/
        SKILL.md
        README.md
        CHANGELOG.md
        templates/              <-- files a skill copies into your project
        references/             <-- detail the SKILL.md points to
        scripts/                <-- supporting scripts
LICENSE                         <-- MIT, applies to the whole repo
CONTRIBUTING.md
README.md                       <-- this file
```

## Versioning

The plugin follows [semantic versioning](https://semver.org/):

- **Patch** (`1.0.x`) — bug fixes to existing skills
- **Minor** (`1.x.0`) — new skill added or non-breaking feature to an existing skill
- **Major** (`x.0.0`) — breaking change to a skill's inputs or outputs

See each skill's `CHANGELOG.md` for skill-level history, and the [GitHub Releases](https://github.com/kugamon/salesforce-isv-skills/releases) page for plugin-level releases.

## Contributing

This collection is maintained by Kugamon. Outside pull requests aren't accepted, but issues are welcome: if a skill gives wrong results, or you'd like a new one, open an [issue](https://github.com/kugamon/salesforce-isv-skills/issues) with the skill and what you saw, or what the new skill should do.

[CONTRIBUTING.md](CONTRIBUTING.md) describes how the skills are built.

The MIT license lets you fork and adapt it for your own use.

## License

[MIT](LICENSE) — © 2026 Kugamon LLC. You are free to use, modify, and redistribute any skill in this repository, including commercially, provided the license and copyright notice are preserved.

## About Kugamon

[Kugamon](https://kugamon.com) builds Quote-to-Cash, Subscription, and Digital Sales Room apps native to Salesforce. These skills are extracted from our internal tooling and shared with the Salesforce ISV community.
