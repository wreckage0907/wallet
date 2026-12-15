<!--
Title this PR as a conventional commit (`feat:`, `fix:`, `chore:` ...). The Semantic
Commits job runs commitlint over the titles, so a plain sentence will fail CI.
Keep the description to what a reviewer needs to read the diff. Do not paste agent
session links.
-->

## What and why

<!-- The change, and the problem it solves. Link the issue: "Closes #123". -->

## How it works

<!-- Only if a reviewer would not get it from the diff: the shape of the change, any
     trade-off you rejected, or an invariant that is easy to break later. -->

## Testing

<!-- What you ran, and what you checked by hand. e.g.
     - `bench --site demo.localhost run-tests --app wallet`
     - `cd frontend && yarn lint && yarn build`
     - e2e via the agent-browser skill signed in as a real (non-Administrator) user -->

## Screenshots

<!-- For anything touching the PWA or the desk UI. Before/after is ideal. Delete if not
     applicable. -->

## Checklist

- [ ] Commit titles follow conventional commits (`feat:`, `fix:`, `chore:` ...)
- [ ] No secrets, real account numbers, or imported statement data in the diff
- [ ] Owner isolation still holds: new queries and permissions stay scoped to `owner`
- [ ] Docs or `AGENTS.md` updated if behaviour or setup changed
- [ ] Pre-commit hooks pass locally (`pre-commit run --all-files`)
