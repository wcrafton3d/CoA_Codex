# CoA Codex --- Project Context

**Last updated:** 2026-11-28\
**Repository:** `https://github.com/wcrafton3d/CoA_Codex.git`\
**Application:** Discord fantasy-world Codex/wiki bot\
**Stack:** Python, discord.py, SQLite

## 1. Purpose

This is the durable handoff/context document for the CoA Codex project.
A new ChatGPT Work/Codex session should read this file before making
changes.

Development rules:

-   Inspect current source before editing it.
-   Prefer small, isolated, testable changes.
-   Preserve production data and backwards compatibility.
-   Run syntax/database checks before live Discord tests.
-   Review `git diff` before commits.
-   Back up production SQLite before migrations/significant deployments.
-   Never commit credentials, `.env`, databases, SSH keys, or tokens.
-   Never run the local and OCI Discord bots simultaneously when they
    share the same token.

## 2. Collaboration style

Development has proceeded in explicit checkpoints. The preferred
workflow is cautious and step-by-step rather than large batches. Avoid
unrelated refactors during feature work. Explain the intent of a change,
inspect the exact implementation, test it, then proceed.

The user is comfortable with PowerShell, SSH, Git, Python, and SQLite
when commands and checkpoints are explicit.

## 3. Local environment

-   Windows
-   Python 3.10
-   discord.py 2.7.1
-   python-dotenv 1.2.1
-   Repository: `https://github.com/wcrafton3d/CoA_Codex.git`

Important repository files include `bot.py`, `.gitignore`,
`.env.example`, `requirements.txt`, and this `PROJECT_CONTEXT.md`.

Local/runtime files must not be committed, including `.env`, `wiki.db`,
database backups, credentials, and tokens.

Historically ignored local files include:

-   `wiki-pre-category-migration.db`
-   `CoA_Banner.png`
-   `CoA_Logo.png`
-   `CoA_Logo128x128.ico`
-   `desktop.ini`
-   `github_token.txt`

`github_token.txt` contains credential-like material and must never be
committed.

## 4. Production environment

Production runs on Oracle Cloud Infrastructure Always Free:

-   Ubuntu 24.04 ARM64 (`aarch64`)
-   Ampere A1 Flex VM
-   1 OCPU / 6 GB RAM
-   50 GB boot volume
-   Python 3.12.3 available as `python3`
-   Project path: `/home/ubuntu/CoA_Codex`
-   systemd service: `coa-codex.service`
-   virtualenv Python historically:
    `/home/ubuntu/CoA_Codex/.venv/bin/python`

Useful commands:

``` bash
sudo systemctl status coa-codex.service --no-pager
sudo systemctl stop coa-codex.service
sudo systemctl start coa-codex.service
sudo systemctl restart coa-codex.service
journalctl -u coa-codex.service -n 50 --no-pager
```

### Critical Discord-token rule

Local and production use the same Discord bot identity/token. Never
intentionally run both simultaneously. Doing so previously caused
Discord error `40060 Interaction has already been acknowledged`.

Before local live testing: stop production, confirm it is inactive,
start local. Stop local before restarting production.

## 5. Discord configuration

Configuration is loaded through `.env`. Relevant variables include:

-   `DISCORD_GUILD_IDS`
-   `WORLD_BUILDER_ROLE_IDS`

Worldbuilder roles gate authoring/management operations. Never hardcode
private credentials into source.

## 6. Current slash commands

The bot has included:

-   `/wiki`
-   `/wiki-home`
-   `/wiki-link`
-   `/wiki-search`
-   `/wiki-tag`
-   `/wiki-add`
-   `/wiki-edit`
-   `/wiki-delete`
-   `/wiki-category-add`
-   `/wiki-category-edit`
-   `/wiki-category-delete`
-   `/wiki-manage`

The category commands above were deployed in Phase 3C. Phase 3 Category
Registry Integration, including management-panel integration and
registry-controlled entry authoring, is complete.

## 7. SQLite architecture

Database: `wiki.db`

### wiki_entries

Current logical schema:

``` text
id          TEXT PRIMARY KEY
title       TEXT NOT NULL
category    TEXT NOT NULL
content     TEXT NOT NULL
tags        TEXT
image_url   TEXT
```

### wiki_relationships

Stores links/relationships among Codex entries. Preserve existing
relationship data during migrations.

### wiki_entry_pages

Phase 4A added and deployed this ordered page store:

``` sql
CREATE TABLE IF NOT EXISTS wiki_entry_pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id TEXT NOT NULL,
    page_number INTEGER NOT NULL CHECK (page_number >= 1),
    content TEXT NOT NULL,
    FOREIGN KEY (entry_id) REFERENCES wiki_entries(id) ON DELETE CASCADE,
    UNIQUE(entry_id, page_number)
)
```

The numeric ID is stable when a page moves. Page numbers are one-based and
contiguous within each entry. During the Phase 4 transition,
`wiki_entries.content` remains a compatibility mirror of page 1.

### wiki_categories

Authoritative category registry foundation:

``` sql
CREATE TABLE IF NOT EXISTS wiki_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT,
    icon TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
)
```

Default seeded categories:

  ------------------------------------------------------------------------
                  Order Category         Icon             Description
  --------------------- ---------------- ---------------- ----------------
                     10 World            🌎               World-level lore
                                                          and foundational
                                                          information.

                     20 Location         📍               Places, regions,
                                                          settlements, and
                                                          geographic
                                                          features.

                     30 NPC              👤               Non-player
                                                          characters and
                                                          notable
                                                          individuals.

                     40 Faction          ⚔️               Organizations,
                                                          factions, and
                                                          political
                                                          groups.

                     50 Bestiary         🐉               Creatures and
                                                          monsters
                                                          encountered in
                                                          the world.
  ------------------------------------------------------------------------

The registry is intended to become authoritative so new categories do
not require Python edits.

## 8. Initialization/migration

The application contains:

-   `initialize_database()`
-   `migrate_database()`
-   `initialize_seed_content()` (replaces `initialize_categories()` in the
    deployed startup-seeding checkpoint)

The deployed startup-seeding checkpoint adds `wiki_bootstrap`, with a single
row (`id=1`) and state `pending` or `complete`. `initialize_database()`
creates this record transactionally with the base tables. An existing
`wiki_entries` table means an existing installation, even when empty, and
is adopted as complete without restoring any starter content. A genuinely
new database is pending. `initialize_seed_content()` inserts starter
categories and entries and marks completion in one transaction. Failed
seeding rolls back and retries at the next startup. See Section 15 for
deployment verification; production uses this once-only seeding behavior.

Migrations must remain safe for existing production data.

## 9. Important tuple/query compatibility rule

Not every wiki query returns the same columns.

Full entry retrieval now includes:

`id, title, category, content, tags, image_url`

Some search/category/tag queries intentionally return fewer columns.
Historical search results may return only three.

**Never globally convert every tuple unpack to six values. Inspect the
exact SELECT first.**

## 10. Phase 1 --- Category Registry Foundation

**Status: COMPLETE and deployed.**

Implemented:

-   `wiki_categories`
-   migration support
-   `initialize_categories()`
-   five default categories including Bestiary
-   descriptions, icons, and `sort_order`

Production verification confirmed `image_url` in `wiki_entries`, all
five registry categories, and at that checkpoint 10 entries / 17
relationships. Those counts are historical, not invariants.

## 11. Phase 2 --- Optional Wiki Images

**Status: COMPLETE, deployed, and production-tested.**

Goal: optional HTTPS image URL on an entry, rendered natively in the
Discord embed without intentionally displaying the raw URL.

Implemented:

-   `image_url TEXT` migration
-   `add_entry(..., image_url=None)`
-   full entry retrieval includes `image_url`
-   `update_entry()` updates `image_url` and returns whether a row was
    affected
-   `WikiEditModal` uses Title, Category, Tags, Image URL, Content
-   validation rejects non-HTTPS URLs
-   display uses:

``` python
if image_url:
    embed.set_image(url=image_url)
```

`/wiki-add` does not currently expose image URL because of Discord modal
input constraints.

Passed tests:

-   set/replace image
-   image renders
-   edit prepopulates URL
-   clear URL removes image
-   `http://` rejected
-   survives restart
-   production verified

Postimg was intermittently unreliable for Discord rendering; other hosts
worked. Treat host failures separately from bot logic where appropriate.

## 12. Git/deployment checkpoint for Phases 1--2

Important completed commit:

`5483dda Add wiki image support and category database migration`

It was pushed to `main` and deployed.

A production backup was created before that deployment, historically
named:

`wiki-before-phase2-20260903-012945.db`

Always make a fresh backup before future migration work.

## 13. Phase 3 --- Category Registry Integration

### Objective

Turn `wiki_categories` into the authoritative Discord-facing category
system.

Desired end state:

-   `/wiki-home` dynamically reads registered categories.
-   Icons/descriptions/order come from SQLite.
-   Empty registered categories still appear.
-   Worldbuilders can add/edit/delete categories through Discord.
-   `/wiki-manage` exposes category management.
-   Entry creation/editing uses registered categories instead of
    unrestricted free-form text.
-   New categories require no source edit or manual SQLite/SSH work.

### Category deletion rule

Do not silently delete a category containing entries. Initial behavior
should refuse deletion until entries are reassigned. A future bulk-move
workflow may be added separately.

### Discord UI constraint

Discord modals cannot contain select/dropdown menus, and modal inputs
are constrained. Registry-controlled category selection may therefore
need to occur outside the entry modal (for example, select category
first, then open the editor).

## 14. Phase 3A --- Dynamic Category Display

**Status: COMPLETE and deployed on 2026-09-08. User accepted the live-test checkpoint; production startup, database, and helper checks passed.**

This is the exact handoff checkpoint as of 2026-09-08.

### Root cause of missing Bestiary

`wiki-home` did not show Bestiary because `get_categories()` still
inferred categories from existing `wiki_entries`. A registered category
with zero entries was therefore invisible.

`get_category_icon()` also still used the old hardcoded icon map.

### Local changes already made

`get_categories()` is now:

``` python
def get_categories():
    """Return all registered Codex categories."""

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT name
        FROM wiki_categories
        ORDER BY sort_order, name COLLATE NOCASE
    """)

    categories = [
        row[0]
        for row in cursor.fetchall()
    ]

    connection.close()

    return categories
```

`get_category_icon()` is now:

``` python
def get_category_icon(category: str) -> str:
    """Return the registered icon for a Codex category."""

    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT icon
        FROM wiki_categories
        WHERE name = ? COLLATE NOCASE
    """, (category,))

    row = cursor.fetchone()

    connection.close()

    if row and row[0]:
        return row[0]

    return "📚"
```

The old `CATEGORY_ICONS` dictionary was deliberately left in place
temporarily. Inspection found no references beyond its definition. It was
removed later during Phase 3F cleanup, after registry-controlled display and
entry authoring were deployed and verified.

### Known consumers

`CodexHomeView.__init__()` calls `get_categories()` and uses
`get_category_icon(category)` to build category buttons.

`display_codex_home()` also calls both helpers for the embed category
list.

`display_category()` also uses `get_category_icon()` for its heading.

### Verification and accepted checkpoint

-   Earlier syntax/database checks were recorded as passed. Fresh
    in-memory syntax compilation passed with bundled Python 3.12.14.
    In this Codex environment, `python` was unavailable and `py` found
    no installation; the pinned requirements were installed in a temporary
    dependency directory for testing. Python 3.10 remains the historical
    local runtime, not the interpreter used for this checkpoint.
-   Read-only SQLite integrity and registry checks passed. All five
    categories have the expected icons/order, `image_url` exists, and no
    entry category is unregistered. Local data contained 10 entries and
    15 relationships, including one Bestiary entry; these are checkpoint
    counts, not production invariants.
-   Offline checks using the actual home view and category callbacks
    passed for the category list, dragon icon, required order, and all
    five category browsers, including Bestiary's existing entry.
-   OCI was stopped and confirmed inactive with `MainPID=0` before the
    local bot started. The local bot logged in and registered commands
    successfully using Python 3.12.14 and the pinned requirements.
-   Discord automation could not establish input focus, so it did not
    complete the live command/button checks. The local process was stopped
    and its exit verified before restoring OCI. Production was confirmed
    active and connected to Discord.
-   The user subsequently reported running the live command, manually
    checking the `/wiki-home` button, verifying the Bestiary category
    button, and restarting OCI. The user explicitly accepted Phase 3A
    as complete. The requested test destination was Test Server
    (`1536381888447643699`), `#general`.
-   Detailed icon/order and all-category regression checks above are
    recorded as offline evidence. The user's report explicitly confirms
    the live Bestiary button check.

### Empty-category behavior

A registered category remains listed on home even with zero entries.
Clicking it sends an ephemeral "There are no entries in the ... category"
message and leaves the home view unchanged; it does not open an empty
category browser. The current browser path does not distinguish an empty
registered category from a nonexistent category by registry validation.

This response path passed an offline simulation of an empty query result
for registered Bestiary. No category or entry was created or deleted,
and no database was modified for this simulation. Local Bestiary already
has an entry, so this was not an empty-category live test.

### Deployment checkpoint --- 2026-09-08

-   Feature commit: `f2c71bc60dab421b007c10763546912ed063c897`
    (`Integrate category registry display and record Phase 3A checkpoint`).
    It includes `bot.py` and the newly tracked `PROJECT_CONTEXT.md`, and
    was pushed to GitHub `main` before deployment.
-   A consistent SQLite backup was created using `sqlite3.Connection.backup`
    and passed integrity verification:
    `/home/ubuntu/CoA_Codex/wiki-before-phase3a-20260908-194347.db`.
-   OCI's HTTPS `git pull` could not authenticate noninteractively.
    Deployment therefore used a verified Git bundle of the pushed `main`
    commit, transferred over SSH, fetched on OCI, and merged with
    `--ff-only`. No GitHub credentials were added to the VM. The usual
    HTTPS pull procedure requires authentication to be resolved before
    reuse; the SSH bundle procedure is an available fallback.
-   Production syntax compilation passed; `coa-codex.service` restarted
    successfully and reconnected to the Discord gateway.
-   Read-only post-deployment checks passed: SQLite integrity, `image_url`
    column, expected registry order, and Bestiary's dragon icon. Production
    retained 12 entries and 19 relationships, matching the backup.
-   Production Bestiary has zero entries. After deployment, the user
    completed the visual `/wiki-home` check and confirmed that the Bestiary
    button is present and displays the expected "no entries" response.
    This confirms the empty-category behavior live in production; the
    visual verification was performed manually, not by automation.
-   The production checkout already had untracked `.venv/` and the Phase 2
    backup; the new Phase 3A backup is also untracked and must not be staged.
    Fetching a bundle does not refresh OCI's `origin/main` tracking ref;
    compare the actual `HEAD` with the pushed commit when checking parity.

Phase 3B is deployed (see Section 15). The unused `CATEGORY_ICONS` cleanup
was kept separate and completed in Phase 3F.

## 15. Proposed Phase 3 roadmap after 3A

### Phase 3B --- Category database helpers

**Status: COMPLETE and deployed on 2026-09-13. Review accepted; all 11 database tests passed locally and on OCI.**

New helpers in `bot.py`:

-   `get_category(category)` returns `(id, name, description, icon,
    sort_order)` or `None` if missing.
-   `category_exists(category)` returns a boolean, including `True` for
    registered categories with no entries.
-   `get_category_entry_count(category)` returns an integer (`0` for an
    empty category), or `None` for an unregistered category.
-   `create_category(name, description=None, icon=None, sort_order=0)`
    returns `success` or `duplicate`.
-   `update_category(category, name, description, icon, sort_order)`
    replaces all fields, returning `success`, `not_found`, or `duplicate`.
    All replacement fields are required; `None` clears description/icon.
    Renames preserve the registry ID and atomically update matching entry
    category strings, including case-only renames. Content, images, tags,
    entry IDs, and relationships are preserved.
-   `delete_category(category)` returns `success`, `not_found`, or `in_use`.
    It refuses deletion if any matching entry exists. A write lock covers
    the usage check and deletion to prevent an intervening write.

Names are trimmed and compared using SQLite `COLLATE NOCASE` (ASCII
case-insensitivity, matching the existing schema). New names must contain
1–50 characters, matching the current entry modal's category limit.
Descriptions/icons accept text or `None`; sort order must be a signed
64-bit integer, not a boolean. Invalid fields raise `ValueError`;
unexpected SQLite errors propagate after rollback and connection cleanup.
Future UI callers must handle those errors and enforce Worldbuilder roles.

The existing display helpers and query tuple shapes are unchanged. No
schema migration or Discord UI wiring was introduced. Category helpers
are not yet called by the management panel or entry authoring flows.

Tests: `python -m unittest discover -s tests -v`, using an available Python
interpreter. This checkpoint used bundled Python 3.12.14. The standard-library
suite in `tests/test_category_registry.py` extracts only named function
definitions from `bot.py`, avoiding its import-time Discord startup and
`.env` access, and runs the real schema initializers on temporary databases.
It covers missing/empty categories, validation, duplicates, ordering/icons,
renames and data preservation, rollback failures, guarded deletion, custom
category deletion persistence, and competing-writer exclusion. All 11 tests
passed; source syntax and diff whitespace checks also passed. During local development, neither bot was started and neither real database
was changed. Deployment verification is recorded below.

**Historical Phase 3B limitation (fixed by the deployed checkpoint below):** startup code ran
`initialize_categories()` with `INSERT OR IGNORE` on every launch, so
renamed/deleted default category names will be re-created on restart.
Startup also seeds fixed entries with default category strings. Resolve
that startup policy in a separate tested checkpoint before offering default
category rename/delete in Discord. Phase 3E must also validate entry writes
against the registry: the deletion lock prevents a write during the check,
but does not prevent a later free-form entry from reusing a deleted name.

### Phase 3B deployment --- 2026-09-13

-   Reviewed feature commit: `f67660be4decd7b3e509129bb2b58d6ae2d58171`
    (`Add category registry management helpers and database tests`), pushed
    to GitHub `main` and deployed using a verified SSH Git bundle and
    fast-forward merge, as established during Phase 3A.
-   Consistent SQLite backup, integrity verified:
    `/home/ubuntu/CoA_Codex/wiki-before-phase3b-20260913-203206.db`.
-   Syntax compilation and all 11 temporary-database tests passed on OCI
    before restarting `coa-codex.service`. The service is active and
    reconnected to Discord; no local bot was running.
-   Post-deployment SQLite integrity passed. Every application row matched
    the backup: 13 entries, 19 relationships, and five categories.
-   No Discord UI changes or production category mutations were made.
    The startup-seeding limitation was addressed by the subsequent checkpoint below.

### Startup seeding checkpoint --- 2026-09-13

**Status: COMPLETE and deployed on 2026-09-13; all 19 tests passed locally and on OCI.**

-   Replaced repeated default-category and fixed-entry insertion with
    `initialize_seed_content()`, controlled by `wiki_bootstrap` (Section 8).
    The five starter categories and five starter entry values are unchanged.
-   Existing installations are adopted without content changes, including
    empty installations and those missing previously deleted defaults.
    Registry renames/deletions and fixed-entry edits/deletions therefore
    survive restarts. New databases receive starter content exactly once.
-   An old database with entries but no registry gets an empty registry
    through schema migration; no categories are inferred or seeded. Such
    installations require a separate category-registration decision. This
    does not affect the current production database with its five categories.
-   Eight restart/migration tests plus all 11 Phase 3B tests pass against
    temporary databases. Coverage includes adoption, empty databases,
    retained renames/deletions/images/relationships, first-run interruption,
    transaction rollback/retry, and older entry-schema migration.
-   Local development used only temporary databases. After review, feature commit `56baa891b84ff1bfe23e6d27a6adea3e8f12a01a` was pushed to GitHub and deployed through the verified SSH Git-bundle procedure.
-   Production backup (SQLite backup API; integrity verified):
    `/home/ubuntu/CoA_Codex/wiki-before-startup-seeding-20260913-213359.db`.
-   Production syntax and all 19 temporary-database tests passed before
    service restart. OCI is active and reconnected to Discord; no local
    bot was running. `wiki_bootstrap` contains exactly `(1, 'complete')`.
-   Post-deployment integrity passed and every application row matched the
    backup: 13 entries, 19 relationships, and five categories. No starter
    content was added to the existing production installation.
-   Downgrading to older bot code restores its repeated-seeding behavior;
    the new completion record cannot prevent an older version from seeding.
    Keep this in mind before permitting category mutations through Discord.

### Phase 3C --- Category management commands/UI

**Status: COMPLETE and deployed on 2026-09-13. Review accepted; all 26
tests passed locally and on OCI. Live Worldbuilder command tests are the
next verification checkpoint.**

Added Worldbuilder-only category management commands:

-   `/wiki-category-add`
-   `/wiki-category-edit`
-   `/wiki-category-delete`

Add/edit use Discord modals with these fields:

-   name
-   description
-   icon
-   sort/display order

Edit and delete use registry-backed autocomplete, preserving
`sort_order, name` ordering and Discord's 25-choice limit. Directly typed
names remain valid command input and are resolved case-insensitively.

The UI handles validation, case-insensitive duplicates, missing/stale
categories, and database errors with ephemeral responses. Edit preloads
all fields. Clearing description or icon stores `NULL`; renaming uses the
Phase 3B transaction that reassigns matching entries without changing
their other data.

Deletion refuses immediately when the category contains entries and tells
the Worldbuilder how many must be reassigned. Empty-category deletion uses
an explicit danger-button confirmation bound to the initiating user. The
atomic Phase 3B helper checks usage again when confirmation is clicked, so
a category that gained an entry meanwhile is not deleted. Cancel, missing,
concurrent-in-use, success, and database-error outcomes remove the expired
confirmation controls.

The sort-order modal parser accepts signed whole numbers within SQLite's
64-bit integer range. Category names retain the 1–50 character helper
rule. Modal descriptions are limited to 1,000 characters and icons to 100
characters; the database helper still accepts any text for those fields.

Tests in `tests/test_category_ui.py` exercise autocomplete, parsing,
modal field/result handling, database-error responses, role gates,
missing/in-use command paths, confirmation ownership, cancel/success, and
the confirmation-time usage race. All 26 tests (the 19 existing database
and startup tests plus seven Phase 3C UI tests) passed with pinned
`discord.py` 2.7.1. Syntax, Python 3.10 grammar, command-name inspection,
and diff checks passed. A no-network startup smoke test disabled
`discord.Client.run`, used a temporary working directory/database, and
confirmed registration of all 12 slash commands, including the three new
category commands. Neither bot was started and no real database was
changed during local development.

### Phase 3C deployment --- 2026-09-13

-   Reviewed feature commit: `ca87e22c4066fd75a3c1b3f827bced524bfa4ad6`
    (`Add Worldbuilder category management commands`), pushed to GitHub
    `main` and deployed through the verified SSH Git-bundle procedure.
-   Consistent SQLite backup, integrity verified:
    `/home/ubuntu/CoA_Codex/wiki-before-phase3c-20260913-215144.db`.
-   Syntax compilation and all 26 tests passed on OCI before service
    restart. `coa-codex.service` is active and reconnected to the Discord
    gateway. Discord runs `setup_hook()` before connecting, so the clean
    connection confirms guild command synchronization completed without
    raising an exception.
-   Post-deployment database integrity passed; `wiki_bootstrap` remains
    complete. Every application row matched the backup: 13 entries, 19
    relationships, and five categories. Deployment did not mutate Codex
    content or category data.
-   No live add/edit/delete operation was performed during deployment.
    Those controlled checks were completed afterward as recorded below.

### Phase 3C live verification --- 2026-09-13

-   In Test Server `#general`, `/wiki-category-add` created the disposable
    empty category `Phase3C Check 20260913`; a case-insensitive duplicate
    was refused.
-   `/wiki-category-edit` renamed it to `Phase3C Verified 20260913` and
    persisted its edited description, icon, and sort order. After restarting
    `coa-codex.service`, a direct registry query confirmed every edited value
    and the zero-entry state survived.
-   `/wiki-category-delete Races` was refused because the category contained
    two entries. The command did not offer a confirmation prompt.
-   Deleting the disposable empty category required the warning confirmation
    and succeeded. A final production query confirmed the disposable row was
    absent, `Races` still contained two entries, all 18 live entries remained,
    and the service was active at commit `19617c0cfd388ed609f26c1911b0b2040342fec7`.
-   Phase 3C production UI verification is complete. The live database now
    has six registered categories, including the user-created `Races`, and
    18 entries; these counts are operational observations rather than seeded
    data invariants.

Entry add/edit still allow free-form categories until Phase 3E. Phase 3D is
complete and deployed as recorded below.

### Phase 3D --- `/wiki-manage` integration

Expose category administration through the existing management interface
so Worldbuilders do not need Python or SQLite access.

Local implementation is ready for review. `/wiki-manage` now includes
Create Category, Edit Category, and Delete Category buttons. Create opens the
existing category modal. Edit and delete load registered categories in
registry order and present a category picker; the selected action reuses the
existing edit modal and guarded deletion confirmation behavior. The picker
and management panel remain bound to the Worldbuilder who opened them.

The two new UI tests cover panel exposure, modal/picker routing, populated
category refusal, and empty-category confirmation. Source compilation,
`git diff --check`, and all 28 tests pass locally with bundled Python 3.12.14
and pinned `discord.py` 2.7.1. The local bot was not started and no local or
production database content was changed during Phase 3D development.

### Phase 3D deployment --- 2026-09-14

-   Reviewed feature commit `4e43a77bee694d3ba456c085360c26f1ce309346`
    (`Integrate category tools into wiki management`) was pushed to GitHub
    `main` and deployed through the verified SSH Git-bundle procedure.
-   A consistent SQLite backup was created with the backup API and passed
    integrity verification:
    `/home/ubuntu/CoA_Codex/wiki-before-phase3d-20260914-033412.db`.
-   Source compilation and all 28 tests passed on OCI before restart.
    `coa-codex.service` restarted successfully and connected to the Discord
    gateway.
-   Post-restart integrity matched the backup: 18 entries, 25 relationships,
    six categories, and bootstrap marker `(1, 'complete')`.
-   The user completed the non-mutating `/wiki-manage` visual check in the
    Test Server. Create Category, Edit Category, and Delete Category were all
    present, and Edit Category opened the registered-category dropdown. No
    production category change was submitted. Phase 3D is complete.

### Phase 3E --- Registry-controlled entry categories

Replace free-form category assignment with registered-category
selection/validation. Because select menus cannot live inside modals,
likely choose the category before opening the remaining entry editor.

Preserve existing authoring behavior while migrating.

Local implementation is ready for review. `/wiki-add`, `/wiki-edit`, and the
Create Entry/Edit Entry paths in `/wiki-manage` now present the ordered
registered-category picker before opening the existing entry modal. The edit
picker marks the entry's current category as selected. Picker pages contain
at most 25 categories and include Previous/Next controls when needed, so all
registered categories remain assignable as the registry grows.

The entry modals no longer accept free-form category text. `add_entry()` and
`update_entry()` independently validate the selected category inside an
immediate write transaction, store the registry's canonical category name,
and return explicit duplicate/not-found/invalid-category results. This closes
the stale-selection and non-UI write paths without adding a schema migration
or changing existing entry rows.

New tests cover write-time validation and canonicalization, unchanged data on
invalid writes, modal field preservation, every slash/management entry path,
picker ownership and ordering, stale selections, an empty registry, and
multi-page category selection. Source compilation, Python 3.10 grammar,
`git diff --check`, and all 35 tests pass locally with bundled Python 3.12.14
and pinned `discord.py` 2.7.1. A no-network import smoke test also registered
all 12 slash commands with `discord.Client.run` disabled. Neither bot was
started and no real database was changed during this checkpoint.

### Phase 3E deployment --- 2026-09-14

-   Reviewed feature commit `50d13798816f1b3b59d19d4db38e09bb9f796d86`
    (`Require registered categories for wiki entries`) was pushed to GitHub
    `main` and deployed through the verified SSH Git-bundle procedure.
-   A consistent SQLite backup passed integrity verification:
    `/home/ubuntu/CoA_Codex/wiki-before-phase3e-20260914-215359.db`.
    It contained 19 entries, 25 relationships, six categories, and the
    complete bootstrap marker.
-   Source compilation and all 35 tests passed on OCI before restart.
    `coa-codex.service` restarted successfully and connected to the Discord
    gateway.
-   Post-restart integrity and counts matched the backup. A registry join
    confirmed that every live entry uses a registered category.
-   The user completed the non-destructive Discord UI checks. `/wiki-add` and
    `/wiki-edit`, plus Create Entry and Edit Entry from `/wiki-manage`, all
    presented the registered-category selection flow correctly. No production
    entry change was submitted. Phase 3E production verification is complete.

### Phase 3F --- Cleanup

After registry behavior is authoritative and tested:

-   inspect/remove obsolete hardcoded category structures
-   update comments/docstrings
-   regression test
-   update this document

Local cleanup is ready for review. The unused `CATEGORY_ICONS` dictionary was
removed after a repository-wide reference audit confirmed that its definition
was its only remaining occurrence. Category icons continue to come from
`wiki_categories.icon` through `get_category_icon()`, including the existing
book fallback. The entry-write and category-deletion docstrings now describe
the deployed registry validation, explicit result values, canonical spelling,
and shared write-lock behavior. No active category helper or pagination
constant was removed. Python compilation, Python 3.10 grammar parsing, the
offline startup/command-registration smoke test, and all 35 automated tests
pass locally.

### Phase 3F deployment --- 2026-09-14

-   Reviewed feature commit `421ff705716b724be20b97b2f6d8addf7c432f6d`
    (`Complete category registry cleanup`) was pushed to GitHub `main` and
    deployed through the verified SSH Git-bundle procedure.
-   A consistent SQLite backup passed integrity verification:
    `/home/ubuntu/CoA_Codex/wiki-before-phase3f-20260914-221039.db`.
-   Source compilation and all 35 tests passed on OCI before restart.
    `coa-codex.service` restarted successfully and connected to the Discord
    gateway.
-   Post-restart integrity and counts matched the backup: 19 entries, 25
    relationships, six categories, and bootstrap marker `(1, 'complete')`.
    Every production entry still uses a registered category.
-   Phase 3 Category Registry Integration is complete.

## 16. Phase 4 --- Multi-page wiki entries

**Status: COMPLETE and deployed on 2026-09-15. The Phase 4D Discord lifecycle
check passed, the final cleanup is deployed, and all 64 tests pass locally and
on OCI.**

### Objective

Allow a long Codex entry to contain multiple ordered content pages while
preserving the existing entry identity, title, category, tags, image,
relationships, permissions, and navigation behavior.

### Agreed Discord experience

-   Creating an entry stores the submitted content as page 1.
-   A Worldbuilder-facing **Add Page** button opens another content modal for
    the same entry.
-   Each page accepts at most 4,000 characters, matching Discord's modal text
    input limit and remaining safely below the 4,096-character embed
    description limit.
-   Entry readers use Previous and Next buttons and a `Page X / Y` indicator.
-   A one-page entry continues to look and behave like the current entry where
    possible; unnecessary page controls should not clutter it.
-   Editing targets one selected page. Page-management controls must remain
    restricted to Worldbuilders.
-   A later convenience control may save the current page and immediately open
    the Add Page flow.

Normal Discord modal submissions will not be automatically chunked. Discord
will not submit more than 4,000 characters from one text input, and automatic
splitting would create arbitrary page boundaries. File/text import and
automatic paragraph-aware chunking remain separate future enhancements. Phase
4 must still inspect existing production content lengths and preserve any
legacy oversized value without loss during migration.

### Phase 4A --- Page data foundation

-   Reconcile every entry query and tuple consumer before changing schema.
-   Design and review a `wiki_entry_pages` table (or an equivalent normalized
    structure) with stable entry ownership, deterministic page order, and no
    duplicate page positions.
-   Define deletion and transaction behavior explicitly so entry deletion
    cannot leave orphan pages and failed page writes roll back cleanly.
-   Migrate every existing entry's content into page 1 without changing entry
    IDs or metadata. Inspect the production maximum content length before
    finalizing migration behavior.
-   Add database helpers and temporary-database tests first. Do not alter the
    Discord interface in this checkpoint.

**Intended result:** storage and helper behavior support one or more pages while
all existing entries remain readable and unchanged from a user's perspective.

#### Phase 4A local checkpoint --- 2026-09-14

The read-only production audit found 19 entries, 25 relationships, six
categories, no orphan relationship endpoints, and no existing page table.
Content lengths range from 49 to 4,000 characters; no production entry is
blank, null, or over Discord's modal limit. SQLite integrity passed. Foreign
key declarations exist on `wiki_relationships`, but enforcement is disabled by
default on ordinary connections, so entry deletion must enable it explicitly.

The local implementation:

-   creates `wiki_entry_pages` transactionally and backfills every existing
    content value into page 1 without imposing a database length limit
-   keeps the existing `wiki_entries.content` value synchronized with page 1
    so all current Discord reads and tuple shapes remain compatible
-   makes fresh seeding, entry creation, entry editing, and entry deletion
    maintain the page invariant atomically
-   adds ordered page reads/counts plus append, update, delete, and one-position
    move helpers; mutations use stable page IDs and immediate write locks
-   refuses deletion of the only page, closes ordering gaps after deletion,
    preserves stable IDs during moves, and validates new page content at
    1--4,000 characters
-   enables foreign keys for entry deletion so both pages and existing
    relationships cascade in the same transaction
-   leaves all Discord display, navigation, and management UI unchanged for
    the Phase 4A checkpoint

Migration against a disposable clone of the local database preserved all 10
entries exactly, created 10 matching page-1 rows, produced zero mirror
mismatches, and retained SQLite integrity. The complete local suite now has 45
tests, including 10 focused Phase 4A tests for legacy oversized content,
idempotence, seeding, rollback, locking, stable ownership, ordering, mirroring,
and cascade deletion.

#### Phase 4A deployment checkpoint --- 2026-09-15 UTC

-   The roadmap definition was committed as `b5dec9c` and the reviewed Phase
    4A implementation was committed as `177c64f`; both commits were pushed to
    `main` and deployed to OCI.
-   Before migration, production `wiki.db` was backed up as
    `/home/ubuntu/CoA_Codex/wiki-before-phase4a-20260915-021952.db`.
-   The deployed source compiled successfully and all 45 tests passed on OCI
    before the service restart.
-   `coa-codex.service` restarted successfully, logged in to Discord, and
    connected to the gateway.
-   The production migration preserved 19 entries, 25 relationships, and six
    categories, and created exactly 19 page-1 rows. There are zero missing
    page-1 rows, content mirror mismatches, extra pages, duplicate page
    numbers, ordering gaps, or orphan pages.
-   SQLite reports `integrity_check = ok`, an empty foreign-key check, the
    expected unique `(entry_id, page_number)` index, and the expected
    `ON DELETE CASCADE` page relationship. The bootstrap marker remains
    `(1, 'complete')` and the maximum existing content length remains 4,000.
-   Discord behavior is intentionally unchanged in Phase 4A, so this
    deployment required database and startup verification rather than a new
    live UI mutation.

Phase 4A is complete. Phase 4B can now implement entry reading and page
navigation against the deployed page foundation.

### Phase 4B --- Entry reading and page navigation

-   Render one stored page at a time within Discord's embed limits.
-   Add owner-safe Previous and Next controls with a page indicator.
-   Preserve Back and Home behavior across entry, category, search, and tag
    navigation paths.
-   Handle missing, empty, first, last, and single-page states safely.

**Intended result:** readers can cycle through all pages belonging to the same
entry without producing extra persistent messages or losing their prior
navigation context.

#### Phase 4B local checkpoint --- 2026-09-15 UTC

The local implementation now uses `wiki_entry_pages` as the content source for
both `/wiki` and every entry opened through category, search, tag, related-entry,
and navigation-history paths. A shared embed builder resolves and clamps the
requested page, renders one stored page, and preserves the existing category,
tags, image, and relationship presentation.

Multi-page entries receive owner-bound Previous and Next buttons plus a disabled
`Page X / Y` indicator. The first and last controls disable at their respective
boundaries. One-page entries retain the prior footer and omit all page controls.
The complete navigation row still fits alongside the existing maximum of 20
relationship buttons within Discord's 25-component limit.

Entry navigation history now records the current page number. Following a
related entry and pressing Back therefore restores the same page, while Home
and the category/search/tag history paths retain their existing behavior.
Missing entries, entries with no readable pages, missing requested rows, and
out-of-range stale page numbers fail safely or resolve to the nearest valid
page without replacing the current message with invalid content.

Eight focused Phase 4B tests cover page-store rendering, the unchanged
single-page presentation, first/middle/last controls, owner binding, maximum
component count, related-entry history, `/wiki`, and missing/empty/stale states.
The full local suite contains 53 passing tests. Source compilation, Python 3.10
grammar parsing, and diff whitespace checks pass. The local bot was not started,
the real local database was not changed, and production remains active on the
deployed Phase 4A checkpoint.

#### Phase 4B deployment checkpoint --- 2026-09-15 UTC

-   The reviewed Phase 4B implementation, tests, and local checkpoint were
    committed as `536ba49`, pushed to `main`, and deployed to OCI.
-   Phase 4B changes only entry reads, embeds, and navigation state; it does not
    change the schema or any database write path. No additional production
    database backup was required for this deployment.
-   The deployed source compiled successfully and all 53 tests passed on OCI
    before restart.
-   `coa-codex.service` restarted successfully at 02:49:35 UTC with PID 359482,
    logged in to Discord, and connected to the gateway at 02:49:37 UTC.
-   Post-restart SQLite integrity and foreign-key checks pass. Production still
    has 19 entries and 19 page rows with zero page-1 mirror mismatches.
-   Every production entry currently has one page, so the multi-page controls
    cannot be exercised live without directly changing production data. The
    deployed one-page path omits those controls by design. A controlled live
    multi-page test should follow the Phase 4C Discord page-management flow.

Phase 4B is complete. Phase 4C can now add Worldbuilder page-management actions
on top of the deployed reader and navigation behavior.

### Phase 4C --- Worldbuilder page management

-   Add the agreed **Add Page** action to the entry-management flow.
-   Provide page selection before editing or deleting a page.
-   Support deterministic reordering without duplicate or missing positions.
-   Refuse deletion of the only remaining page and recheck state when a
    confirmation is submitted.
-   Cover stale controls, concurrent changes, role checks, validation errors,
    and database failures.

**Intended result:** Worldbuilders can add, edit, order, and remove entry pages
entirely through Discord while ordinary users retain read-only navigation.

#### Phase 4C local checkpoint --- 2026-09-15 UTC

The local `/wiki-manage` panel now includes **Manage Pages** as its fifth entry
action. It uses the existing entry search and selection flow, then opens an
owner-bound page manager that rechecks the Worldbuilder role on every component
interaction. Page choices use stable numeric page IDs, display page numbers and
content lengths, and paginate in groups of 25 to stay within Discord's select
option limit.

The page manager provides:

-   **Add Page**, which opens a required 1--4,000-character content modal and
    appends through the write-locked Phase 4A helper
-   **Edit Page**, which reloads the selected stable ID before opening the
    modal and refreshes the manager after submission
-   **Move Up** and **Move Down**, which move the selected stable ID exactly one
    position and display current boundary/stale-state results
-   **Delete Page**, which reloads the selection, refuses the sole page,
    requires a separate owner-bound confirmation, rechecks state at submission,
    and reports that remaining pages were renumbered

Modal submissions recheck the Worldbuilder role. Missing entries/pages,
concurrent deletion or reordering, validation failures, and SQLite errors
produce ephemeral errors without guessing at state. A preserved legacy page
over 4,000 characters is shown in the manager but cannot be opened in Discord's
4,000-character editor, preventing silent truncation or data loss.

Ten focused Phase 4C tests cover layouts, stable selection, lists over 25 pages,
owner and role checks, Add/Edit/Delete/Move behavior, only-page protection,
stale state, legacy oversized content, database failures, and integration with
the management entry-search flow. The complete local suite contains 63 passing
tests. The local bot was not started, the real local database was not changed,
and production remains active on the deployed Phase 4B checkpoint.

#### Phase 4C deployment checkpoint --- 2026-09-15 UTC

-   The reviewed Phase 4C implementation, tests, and local checkpoint were
    committed as `8ea7f0e`, pushed to `main`, and deployed to OCI.
-   Before enabling page mutations, production `wiki.db` was backed up with
    SQLite's backup API as
    `/home/ubuntu/CoA_Codex/wiki-before-phase4c-20260915-031912.db`. The backup
    passed integrity checking and contains 19 entries, 19 pages, 25
    relationships, and six categories.
-   The deployed source compiled successfully and all 63 tests passed on OCI
    before restart.
-   `coa-codex.service` restarted successfully at 03:20:17 UTC with PID 360549,
    logged in to Discord, and connected to the gateway at 03:20:19 UTC.
-   Post-restart SQLite integrity and foreign-key checks pass. Production still
    has 19 entries, 19 pages, 25 relationships, six categories, and zero page-1
    mirror mismatches; deployment itself did not change application data.
-   The controlled Discord Add/Edit/Move/Delete exercise remains for Phase 4D.
    Do not create a production page merely to prove the controls during this
    deployment checkpoint.

Phase 4C is complete and deployed. Phase 4D can now verify the complete
multi-page lifecycle in the Test Server and perform final cleanup.

### Phase 4D --- Verification, deployment, and cleanup

-   Run migration, helper, UI, navigation, permission, rollback, restart, and
    regression tests.
-   Verify existing one-page entries and a controlled multi-page entry in the
    Test Server without risking production lore.
-   Preserve the standard stop-local/start-production token discipline.
-   Back up production SQLite before deploying the migration, verify database
    integrity and row preservation afterward, and record the checkpoint here.
-   Remove obsolete single-page assumptions only after the multi-page paths
    are deployed and verified.

**Intended result:** multi-page entries are production-safe, fully managed in
Discord, and documented without mixing unrelated category UI work into the
phase.

#### Phase 4D verification and local cleanup checkpoint --- 2026-09-15 UTC

-   The user confirmed that the controlled Discord lifecycle test passed in
    Test Server `#general`. The agreed scope covered multi-page reader
    navigation and the Worldbuilder Add, Edit, Move, and Delete flows,
    including final-page protection.
-   The live database contained 20 entries, 24 pages, 25 relationships, and
    six categories before and after the test. `vampires` is the only current
    multi-page entry and has five pages. These are legitimate content changes
    made after the Phase 4C deployment snapshot, which contained 19 entries
    and 19 pages; the Phase 4D test left no temporary entry behind.
-   Before the live test, SQLite's backup API created
    `/home/ubuntu/CoA_Codex/wiki-before-phase4d-live-test-20260915-174900.db`.
    The backup passed integrity checking and contains the same 20 entries, 24
    pages, 25 relationships, and six categories.
-   All 63 deployed tests passed on OCI before the live test. Afterward,
    production still had zero missing or mismatched page-1 mirrors, SQLite
    reported `integrity_check = ok`, the foreign-key check was empty, and
    `coa-codex.service` remained active.
-   The cleanup changes content search to inspect every row in
    `wiki_entry_pages`, so terms appearing only on later pages are searchable.
    It preserves the existing five-column result tuple and returns each entry
    once even when several pages match.
-   Create-entry and edit-entry modals now label their initial content field
    **Page 1 Content**, clarifying its relationship to the separate page
    manager.
-   `wiki_entries.content` remains intentionally as the synchronized page-1
    compatibility mirror. Existing tuple contracts and entry metadata editing
    still depend on it, so removing it is outside this cleanup.
-   One focused search regression test raises the complete local suite to 64
    passing tests. Source compilation and diff whitespace checks also pass.
-   The cleanup is local and uncommitted. The local bot remains stopped and
    OCI remains the live bot at the deployed Phase 4C commit.

At this local checkpoint, Phase 4D still needed review, commit, push,
deployment, and post-restart verification before Phase 4 could be marked
complete.

#### Phase 4D deployment checkpoint --- 2026-09-15 UTC

-   The reviewed Phase 4D cleanup, regression test, and local checkpoint were
    committed as `ddceb43`, pushed to `main`, and deployed to OCI through the
    verified Git bundle workflow.
-   The deployed source compiled successfully and all 64 tests passed on OCI
    before restart.
-   `coa-codex.service` restarted successfully at 18:09:38 UTC with PID
    368698, logged in with the Discord token, and connected to the gateway at
    18:09:39 UTC.
-   Post-restart production remained at 20 entries, 24 pages, 25
    relationships, and six categories, with zero page-1 mirror mismatches.
    SQLite reports `integrity_check = ok` and an empty foreign-key check.
-   The verified Phase 4D backup remains at
    `/home/ubuntu/CoA_Codex/wiki-before-phase4d-live-test-20260915-174900.db`.
-   The local bot remained stopped throughout deployment. The ignored
    `assets/` directory was not committed, transferred, or deployed.

Phase 4 is complete. Long entries now have ordered storage, reader navigation,
Worldbuilder page management, full-page content search, tested rollback and
permission behavior, and a verified production lifecycle.

#### Post-Phase 4 home-banner local checkpoint --- 2026-10-02

The animated Codex home banner is implemented locally for review:

-   `static/coa-codex-home-banner.webp` is a tracked production UI asset. It
    is a 1.66 MB animated WebP with 80 frames at 1200 × 300 pixels.
-   `HOME_BANNER_URL` points to the asset's public raw GitHub `main` URL. The
    finished file must be pushed before Discord can retrieve it.
-   `build_codex_home_embeds()` returns a banner-only embed followed by the
    existing Codex home-content embed.
-   New `/wiki-home` responses and every Home navigation path send both embeds
    in one message. Category, entry, search, and tag views retain their existing
    single-embed rendering, so the banner appears only on the home page.
-   The existing buttons remain attached to the same message beneath the home
    content embed. Category order, home history, and owner-bound navigation are
    unchanged.
-   Two focused tests cover initial two-embed ordering and restoration through
    both interaction-edit paths. The full local suite now contains 66 passing
    tests; source compilation, Python 3.10 grammar parsing, and diff whitespace
    checks pass.
-   The unrelated untracked `tools/` directory is outside this change. The
    local bot was not started and production was not changed.

This enhancement needs review, commit, push, deployment, and a visual Discord
check confirming that the animated banner loads above the existing home panel.

#### Post-Phase 4 home-banner deployment checkpoint --- 2026-10-02

-   The reviewed home-banner implementation, asset, focused tests, and local
    checkpoint were committed as `4d295e9` and pushed to `main`. The unrelated
    `tools/` directory remained untracked and outside the commit.
-   The GitHub repository was made public before deployment. The configured raw
    banner URL returned `200 OK`, `Content-Type: image/webp`, and the expected
    1,663,470-byte file.
-   OCI fast-forwarded from `75c5d98` to `4d295e9` through the verified Git
    bundle workflow. The deployed source compiled successfully and all 66 tests
    passed before restart.
-   `coa-codex.service` restarted successfully at 7:02:27 PM EDT
    (23:02:27 UTC) with PID 565757, logged in with the Discord token, and
    connected to the gateway at 7:02:29 PM EDT.
-   Post-restart production contains 35 entries, 48 pages, 62 relationships,
    and six categories. There are zero page-1 mirror mismatches; SQLite reports
    `integrity_check = ok` and an empty foreign-key check. The increased counts
    are live content growth since the Phase 4 checkpoint, not deployment
    writes.
-   This visual-only deployment did not change schema or database write paths,
    so no new database backup was required. The local bot remained stopped.

Deployment is complete. On 2026-11-07, the user reported satisfaction with
the banner's appearance. This confirms visual acceptance of the banner; the
category/tag departure and Home return sequence was not separately reported.

#### Entry edit category picker local checkpoint --- 2026-11-07

The edit-category picker already marks the entry's current category as the
default option. Discord does not submit a select interaction when an already
selected option is chosen again. A dedicated **Keep Current Category** button
now opens the edit modal with the registered current category. The callback
reloads the category and entry, so deleted or renamed state is not silently
accepted. The create-entry picker retains its existing controls. The focused
category UI suite and all 66 offline tests pass with local Python 3.10.6 and
discord.py 2.7.1. This change is local and uncommitted; no live bot was started
and no production data was changed.

#### Entry edit category picker deployment --- 2026-11-07 EST

The approved fix was committed as `bee2eaa`, pushed to `main`, and deployed
to OCI by verified Git bundle and fast-forward merge. The `.agents/`, `tmp/`,
and `tools/` directories were excluded. The deployed source compiled and all
66 tests passed before restart. `coa-codex.service` restarted at 7:14:29 PM
EST (2026-11-08 00:14:29 UTC) with PID 964395 and connected to Discord at
7:14:31 PM EST. The production database had 69 entries, 83 pages, 68
relationships, and six categories at this checkpoint. Integrity passed, the
foreign-key check was empty, and there were zero page-1 mirror mismatches or
unregistered entry categories. No backup was needed because this release
changes no schema or database write path. A live Discord check of the new
button remains pending.

## 17. Navigation considerations

The Codex uses state/history navigation helpers for home, category,
entry, tags, and tag views. Preserve back/navigation behavior when
adding management UI.

`CodexHomeView` dynamically creates category buttons and includes Browse
Tags.

Historically it slices categories with `categories[:20]`. As category
count grows, Discord component limits may require pagination or a select
menu.

## 18. Category browser considerations

`get_category_entries(category)` historically selects:

`id, title, category, content, tags`

Do not add `image_url` or change tuple shape unless consumers need it.

An empty registered category is valid and should be distinguished from a
nonexistent category.

## 19. Production deployment procedure

Before deployment:

1.  local tests pass
2.  review `git diff`
3.  confirm no secrets/databases staged
4.  commit/push
5.  SSH to OCI
6.  inspect production repo status
7.  back up `wiki.db`

Example:

``` bash
cp wiki.db "wiki-before-change-$(date +%Y%m%d-%H%M%S).db"
```

Deploy:

``` bash
git pull origin main
sudo systemctl restart coa-codex.service
sudo systemctl status coa-codex.service --no-pager
journalctl -u coa-codex.service -n 50 --no-pager
```

Verify clean startup, migrations, DB integrity, Discord connection, and
changed behavior.

## 20. Git safety checklist

Before commits:

``` bash
git status
git diff
git diff --cached
```

Never commit:

-   `.env`
-   Discord token
-   GitHub token
-   SSH private key
-   `wiki.db`
-   database backups
-   accidental OS metadata

The local `assets/` directory is also ignored. It contains source artwork
and images intended for entry `image_url` values after external hosting is
chosen. These files remain outside application commits and deployment
bundles. Approved artwork needed at runtime is copied into tracked `static/`.

Keep feature commits focused.

## 21. Standard testing sequence

1.  Inspect current implementation.
2.  Edit locally.
3.  `python -m py_compile .ot.py`
4.  Run targeted SQLite/helper checks.
5.  Inspect `git diff`.
6.  Stop production if local live Discord testing is needed.
7.  Run local bot and test feature/regressions.
8.  Stop local bot.
9.  Commit/push.
10. Back up production DB when appropriate.
11. Deploy.
12. Inspect service/logs.
13. Test production.
14. Update `PROJECT_CONTEXT.md`.

Avoid combining migration, UI redesign, refactoring, and unrelated
cleanup in one unreviewed change.

## 22. Architectural direction

For categories:

**Old:** hardcoded/inferred Python categories → Discord UI

**Target:** `wiki_categories` registry → helpers/validation → Discord UI

This lets Worldbuilders expand the Codex without developer intervention.

For entry content:

**Current Phase 4 architecture:** one wiki entry → ordered content pages →
Discord page navigation and Worldbuilder page management. The legacy
`wiki_entries.content` column mirrors page 1 for compatibility.

Potential future categories discussed as examples include Deities,
Items, Magic, and History. Do not seed them unless requested.

## 23. Category design rules

-   `sort_order` is primary ordering; name is deterministic secondary
    ordering.
-   Names are unique with `COLLATE NOCASE`.
-   Icons come from `wiki_categories.icon`, with `📚` as a reasonable
    fallback.
-   Descriptions should eventually be surfaced where useful.
-   Empty registered categories remain valid.
-   Deletion must not orphan entries.
-   Revisit the one-button-per-category home UI as category count grows.

## 24. Security

Never place secrets in this document.

Sensitive local materials may include `.env`, Discord token, GitHub
token, and SSH private key. They are intentionally omitted.

If a credential is ever committed, rotate it; merely deleting it from
the latest source does not remove it from Git history.

## 25. ChatGPT Project / Codex handoff

The long-running development conversation is intended to live in the
**CoA Codex Development** ChatGPT Project. This file is the
repository-side context bridge.

Recommended opening instruction for a new coding session:

> Read `PROJECT_CONTEXT.md` first, then inspect the current repository
> and Git status. Continue from the documented checkpoint. Do not make
> changes until you reconcile this document with the actual source tree.
> Preserve the small-step testing and deployment workflow.

If repository state conflicts with this document, the
repository/database are the current technical truth; this document
records intent and history. Report discrepancies before changing
behavior.

## 26. Immediate handoff summary

As of 2026-11-13:

-   Phase 1 category registry: **complete/deployed**
-   Phase 2 image support: **complete/deployed/production-tested**
-   Phase 3 Category Registry Integration: **complete and deployed**
-   Phase 3A local code changes: **made**
-   Phase 3A syntax check: **passed**
-   Phase 3A local DB check: **passed**
-   Phase 3A: **complete; user accepted the live Bestiary button check**
-   See Section 14 for live versus offline verification scope and empty-category behavior.
-   Phase 3A changes: **committed, pushed, and deployed; see Section 14**
-   Phase 3B helpers: **committed, pushed, and deployed; 11 tests passed locally and on OCI**
-   Startup seeding prerequisite: **committed, pushed, deployed, and
    verified without application-row changes**
-   Phase 3C commands/UI: **complete; committed, pushed, deployed, and live
    tested; all add/duplicate/edit/restart/delete safeguards passed**
-   Phase 3D `/wiki-manage` integration: **complete; committed, pushed,
    deployed, and visually verified in Discord; 28 tests pass locally and on OCI**
-   Phase 3E registry-controlled entry categories: **complete; committed,
    pushed, deployed, and verified in Discord; 35 tests pass locally and on OCI**
-   Phase 3F cleanup: **complete; committed, pushed, deployed, and verified;
    all 35 tests pass locally and on OCI**
-   Phase 4 multi-page wiki entries: **complete, committed, pushed, deployed,
    and production-verified; the Discord lifecycle test passed and all 64
    tests pass locally and on OCI**
-   Animated home banner: **committed as `4d295e9`, pushed, deployed, and
    connected on OCI; all 66 tests pass locally and on OCI; final visual
    `/wiki-home` banner appearance was accepted by the user on 2026-11-07**
-   Corunum map integration: **implemented locally on 2026-11-13; 24 pins,
    map picker, and navigation; committed as `0ce3e23`, pushed, and deployed;
    72 offline tests pass locally and on OCI; live visual check pending**.
    See Section 29.
-   Corunum map renumbering: **revised locally on 2026-11-13 to match the
    updated 1–24 key and overlay; accepted by the user, committed as
    `85446cd`, pushed, and deployed; live visual check pending**.
    See Section 30.
-   `PROJECT_CONTEXT.md`: **tracked; deployment checkpoint recorded**
-   Local bot: **stopped**; OCI: **active and connected on the Corunum map
    deployment with verified database integrity**.
-   Treat OCI as the live bot until explicitly stopped.
-   Do not start local while production is live.

**Current checkpoint:** the user approved the deployed Solmaro and Myvilion
map on 2026-11-28. Future map and player onboarding ideas are in Section 32.

## 27. Maintenance rule

Update this file whenever:

-   a phase completes
-   schema changes
-   deployment architecture changes
-   a major design decision changes
-   commands/workflows are added
-   limitations are introduced/resolved
-   the handoff checkpoint changes

Keep it readable at session start but detailed enough that a new
development agent does not need to guess at architectural intent.

## 28. Reusable project Skills --- 2026-10-05

Four repository-scoped Skills are available under `.agents/skills/`, with
invocation metadata in each Skill's `agents/openai.yaml`:

- `$coa-developer`: implement focused application changes while preserving
  category, page, permission, navigation, and database contracts.
- `$coa-test-review`: review changes and run isolated offline verification;
  distinguish automated evidence from pending live Discord checks.
- `$coa-deployment`: prepare and execute authorized releases to the existing
  OCI service, using consistent backups when appropriate, verified revisions,
  and the established Git-bundle deployment workflow.
- `$coa-context-keeper`: reconcile this document with source and verified
  checkpoint evidence, preserving historical versus current status.

Each Skill reads this document and current project state before acting.
Automatic selection remains enabled by default. These are project workflow
instructions; creating them did not change application code, deploy a release,
or start either bot. The banner appearance was later accepted on 2026-11-07.

## 29. Corunum map integration --- local checkpoint, 2026-11-13

The user accepted `assets/codex-images/corunum-landmarks-v5-enhanced-2x.png`
as the map artwork. The local implementation adds a 2508 × 2508 pinned JPEG
under tracked `static/`, derived from that artwork. Pin centers are exactly
twice the measured centers of the corresponding dots in the 1254 × 1254
overlay. The location manifest in `static/corunum-map-locations.json` records
the 24 names, numbers, and source coordinates from the current local key.
Numbers 1, 11, and 22 have no listings in that key and receive no pins.

`/wiki-map` and the Codex home Map button open the pinned image and a
24-option location picker. A selected pin resolves its Codex entry by current
title, so an entry created later can become available without changing the
map. Missing entries produce an ephemeral notice and leave the map open.
Readers can return to the map from a selected entry with Back; the map also
has Back and Home controls. The `static/` map is a runtime asset, whereas
the original artwork remains in ignored `assets/`.

Before release, local Python 3.10 compilation, all 72 offline tests,
`git diff --check`, and an isolated startup smoke check passed. The startup
check confirmed `/wiki-map` registration and a 24-option map view without
starting a live bot.

### Map deployment checkpoint --- 2026-11-13

-   The map code, coordinate manifest, 1,944,357-byte runtime JPEG, and tests
    were committed as `0ce3e23` and pushed to GitHub `main`. The public raw
    image returned `200`, `Content-Type: image/jpeg`, and the expected size.
    Ignored `assets/` and unrelated `.agents/`, `tmp/`, and `tools/` were not
    included.
-   OCI was inspected at prior HEAD `a8eef73`, with no tracked changes and an
    active service. Its existing untracked `.venv/` and database backups were
    preserved. The verified Git bundle fast-forwarded the checkout to
    `0ce3e23`.
-   OCI Python 3.12.3 compiled the bot and passed all 72 offline tests before
    restart. The local Python bot was stopped. `coa-codex.service` restarted
    at 15:25:00 UTC (10:25:00 AM EST), remained active with PID 1015560, and
    connected to the Discord gateway at 15:25:02 UTC. The deployed HEAD was
    verified as `0ce3e23`.
-   Database counts before and after were 70 entries, 84 pages, six
    categories, and 68 relationships. `integrity_check` returned `ok` and
    `foreign_key_check` returned no rows. This release changes no schema or
    database write path, so no new SQLite backup was created.
-   Live Discord visual verification remains pending. Check image loading,
    pin legibility at normal view and zoom, the 24-option picker, an existing
    entry, a missing entry, and Back/Home behavior in the Test Server.

## 30. Corunum map renumbering --- local checkpoint, 2026-11-13

The user replaced the ignored `locations-key.txt` and
`corunum-base-map-v3_overlay.png` with a complete 1–24 numbering scheme.
`static/corunum-map-locations.json` now matches the new names, sequence,
and measured dot centers. A new `static/corunum-map-pinned-v2.jpg` uses the
same approved 2508 × 2508 artwork, with all 24 pins at twice the overlay
coordinates and larger, heavier numerals. The map URL points to the new
filename so Discord does not reuse the earlier cached map. The old runtime
JPEG remains tracked for now.

The user reports that the existing Codex entry has been retitled from
**Kingdom Adlucem** to **Adlucem**. Pin 1 therefore uses `Adlucem` directly,
without a title alias. No database rows were changed locally for this map
update. The earlier map deployment in Section 29 remains historical truth.
Local Python 3.10 compilation, all 73 offline tests, and `git diff --check`
passed. An image check confirmed 24 key-to-manifest name matches, all 24
centers on their overlay dots, and the 1254 → 2508 size relationship.
The user then moved dot 4 in the overlay to keep the Burkaburr landmark
visible. Its source center changed from `(467.5, 823.5)` to
`(489.5, 815.5)`; the manifest and then-local pinned v2 JPEG were rebuilt
from the same approved artwork. No other location or bot behavior changed.

### Revised map deployment checkpoint --- 2026-11-13

-   The user visually accepted the revised local map and authorized release.
    The 1–24 manifest, bolder pinned image, map URL change, and updated tests
    were committed as `85446cd` and pushed to `main`. The public v2 JPEG
    returned `200`, `Content-Type: image/jpeg`, and 2,181,564 bytes.
-   OCI was at prior HEAD `411a223` with no tracked changes. A verified Git
    bundle fast-forwarded it to `85446cd`. OCI Python 3.12.3 compiled the bot
    and passed all 73 offline tests before restart.
-   `coa-codex.service` restarted at 16:37:13 UTC (11:37:13 AM EST), remained
    active with PID 1016941, and connected to the Discord gateway at
    16:37:14 UTC. Exact deployed HEAD `85446cd` was verified.
-   Production counts remained 70 entries, 84 pages, six categories, and
    68 relationships. `integrity_check` returned `ok`; `foreign_key_check`
    returned no rows. The production entry title `Adlucem` was verified in
    the Location category. This update changes no schema or database write
    path, so no new SQLite backup was created.
-   Discord visual verification of the deployed revised map remains pending.

## 31. Solmaro desert and Shrine of Myvilion --- 2026-11-25 EST

The approved artwork adds desert around Solmaro and the Shrine of Myvilion,
with a small lake and compact ridge beside the preserved river near Emeritus.
The bot uses the approved 1254 × 1254 PNG and lists the shrine as pin 25.
The manifest records the reference overlay dot center; the artwork retains
the approved badge above the shrine.

Release `3fae567` was pushed to GitHub and deployed to OCI by verified Git
bundle. The public PNG returned HTTP 200. Compilation and all 73 offline
tests passed locally and on OCI. `coa-codex.service` restarted at 8:34:14 PM
EST (2026-11-26 01:34:14 UTC) and connected to the Discord gateway. Counts
remained 72 entries, 87 pages, six categories, and 68 relationships. SQLite
integrity and foreign keys passed, and bootstrap was complete. No backup was
needed for this image and picker update. On 2026-11-28, the user reported
that everything looked good. Individual Discord interactions were not
reported separately.

## 32. Possible future developments

- Expand `/wiki-map` into a map menu. Start with Corunum and a regional map
  such as Betweenholds, then add territory maps and settlement or city maps
  as artwork becomes available. Let players move from continent to region
  to settlement and return to the previous map. Each map can have its own
  numbered pins and links to Codex entries.
- Consider a **Getting Started** guide from the Codex home screen. The
  existing field explains how to browse the wiki. Expand it to explain
  entry lookup, search, tag browsing, the map picker, and entry page
  navigation. A player guide could also
  cover how to join play, how to prepare for a first session, what lore to
  read first, and where to ask for help. Link to the group's existing rules
  and character resources when available.
- Consider an **Events** category for recaps of completed story threads.
  Selected recaps can feed an essential lore reading list alongside key
  entries, with links to relevant people and places.

## Wizard Onolis Q&A prototype

The local bot supports `/ask-onolis` and a direct bot mention at the start
of a message. A Discord server nickname of Onolis changes how the mention
appears. Enable the feature with `GEMINI_API_KEY` and a comma-separated
`ONOLIS_CHANNEL_IDS` list. `ONOLIS_MODEL` optionally overrides
`gemini-3.1-flash-lite`. The OCI smoke check generated text with this
model after generation with Gemini 3.8 Flash timed out twice.
Keep the key in the service environment or ignored local configuration.

Only entries tagged `onolis-public` supply lore to the Gemini API.
Review every page of an entry before applying that tag. The bot reads from
SQLite, sends the question and up to four relevant passages, and lists the
entries consulted. The prototype uses one question per request and a shared
25-second cooldown. Test both triggers in the Discord Test Server before
enabling additional channels.

### Onolis voice update deployment

The user reported both Discord triggers working on the initial release.
Commit `5a7360a` adds a warmer, wittier voice, clearer cooldown and no-match
messages, and sentence-boundary handling for clipped replies. It was pushed
and deployed via verified bundle. All 73 offline tests passed locally and
on OCI. The service restarted at 9:28:18 PM EST on November 28, 2026
(02:28:18 UTC on November 29) and connected to Discord. SQLite integrity
and foreign-key checks passed, with 72 entries before and after.
This release changes no database write path. The live voice check is pending.

### Corunum distance reference

The Codex Setting entry contains the scale notes. Onolis can also calculate
straight-line distances between two named Corunum pins using
`static/corunum-map-scale.json`. The Adlucem–Irdor anchor is 705 miles.
The approximate 2,400-mile mainland width is an orientation reference.
Explicit road-distance questions continue through the ordinary lore lookup.

### Getting Started guide deployment

Commit `5662d10` expanded the home guide to cover player commands,
Onolis, and page navigation. The field uses 569 characters. All 73
offline tests passed locally and on OCI. The service restarted on
November 28, 2026 at 10:13:41 PM EST (03:13:41 UTC on November 29)
and connected to Discord. SQLite integrity and foreign-key checks passed
with 72 entries before and after. No new backup was needed for this
display-only update. Live visual review remains pending.
