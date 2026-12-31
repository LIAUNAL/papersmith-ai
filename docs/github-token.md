# Connecting GitHub

Smith installs and runs without a GitHub account: the package is on PyPI and the
forge runs locally. You need a session to push a workspace to a repository,
publish a copy of the dashboard with `smith ui --publish-pages` (`/ui-github`),
or open a pull request against this project.

The chapter [Connect GitHub](https://liaunal.github.io/papersmith-ai/#github-1)
of the interactive guide (English or Spanish) walks through the classic token one screen
at a time. This page also covers the browser login and fine-grained tokens,
which reach only the repositories you choose.

The examples use the account `amalvarezme` and the repository
`amalvarezme/my-paper`. Replace them with yours.

## The short way: log in from the browser

With [GitHub CLI](https://cli.github.com/) there is no token to create by hand:

```bash
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git        # git uses the same session
gh api user -q .login    # should answer: amalvarezme
```

Use a token on a machine without a browser, or to limit what the agents can reach.

## Which token

| | Classic | Fine-grained |
|---|---|---|
| Create it at | <https://github.com/settings/tokens> | <https://github.com/settings/personal-access-tokens/new> |
| Reaches | every repository your account can reach, private ones included | only the repositories you select |
| Starts with | `ghp_` | `github_pat_` |
| Permissions | `repo`, `workflow` and `read:org`; `gist` is optional | Contents and Pull requests: read and write |
| Add for `--publish-pages` | nothing, `repo` covers it | Pages and Administration: read and write |
| Add to edit `.github/workflows/` | nothing, `workflow` covers it | Workflows: read and write |

An agent can do on GitHub whatever the token allows, so leave `delete_repo` and
`admin:org` unchecked and give the token an expiration date; 90 days is
reasonable. Fine-grained tokens do not work for a repository of an organization
you are not a member of; there, use a classic one.

## Use the token

Run `gh auth login`, choose **Paste an authentication token** and paste a classic
token. `gh` keeps the session, and `git` and the agents opened in that terminal
use it without seeing the token.

A fine-grained token goes in an environment variable, which lasts as long as the
terminal. `read -rs` does not show it or leave it in the history:

```bash
read -rs GH_TOKEN && export GH_TOKEN    # paste the token and press Enter
gh auth setup-git
```

## Check it

```bash
gh auth status                  # your user and, for a classic token, its scopes
git push --dry-run origin HEAD  # from a repository: tests access, uploads nothing
```

| Message | Likely cause |
|---|---|
| `Authentication failed` | the token expired, was copied incomplete, or the account password was used |
| `403` or `Permission denied` | a permission is missing, the repository is not selected, or the organization has not approved the token |
| another user answers | another session is active; see `gh auth status` |

## Keep it safe

- Never write it in a project file, a repository URL, a chat, a screenshot or the
  conversation with an agent.
- If it leaks, delete it at once on the page where you created it and generate
  another.
- A connected workspace still keeps your research private by default: its
  `.gitignore` versions the folders and not their contents. The
  [README](../README.md) explains `track_research_content`, which changes that.
- A GitHub Pages site is public even when its repository is private.

Reference: [GitHub's documentation on personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).
