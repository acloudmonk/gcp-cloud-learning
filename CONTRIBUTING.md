# Git and security workflow

## One feature branch and pull request per module

1. Start each module from the latest `main` with `git switch main` and `git pull --ff-only`. Create a dedicated branch such as `git switch -c feature/module-02-iam`.
2. Keep the branch focused on that module, including its lab, notes, examples, and resource links. Document the lab’s goal, prerequisites, commands with placeholders, expected results, and cleanup. Keep raw output in `.local/` or outside the repository.
3. Run `git status --short`. Stage only the files you intend to share, for example `git add -- labs/02-iam/README.md`. Inspect `git diff --cached` for sensitive values and run `git diff --cached --check` for whitespace errors.
4. Write a short, descriptive commit message such as `docs: add IAM lab`. Push with `git push -u origin feature/module-02-iam` and open one pull request into `main`. Include the module number and topic in the title. Use the same branch and pull request for review fixes.
5. Review the **Files changed** tab and verification notes before merging the pull request manually. Then complete the branch cleanup below before starting the next module. [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow)

## Required branch cleanup after merging a pull request

GitHub’s **Automatically delete head branches** setting removes eligible source branches after merge. Verify that the source branch is gone on the merged pull request. Branch protections and repository rules can affect eligibility. For a pull request from a fork, check the fork’s setting and permissions. [Automatic branch deletion](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-the-automatic-deletion-of-branches)

Each contributor must also clean up their own local feature branch. The GitHub setting only handles branches on GitHub. Run the following steps in the checkout where you did the work.

1. Confirm the PR targets this repository’s `main`. In the output below, check that `state` is `MERGED`, `baseRefName` is `main`, and `headRefName` is the local feature branch you intend to remove. Keep the merge commit and PR head commit from the output. [View a pull request with GitHub CLI](https://cli.github.com/manual/gh_pr_view)

   ```bash
   gh pr view YOUR_PR_NUMBER --repo acloudmonk/gcp-cloud-learning \
     --json state,baseRefName,headRefName,headRefOid,mergeCommit
   ```

2. Run `git status --short` and proceed only with a clean working tree. Confirm `git remote get-url origin` points to this repository. Refresh `origin/main`, prune stale remote-tracking refs, and fast-forward local `main`. Stop if any command fails.

   ```bash
   git fetch origin --prune &&
     git switch main &&
     git merge --ff-only origin/main
   ```

3. Replace the placeholders with `headRefName`, `mergeCommit.oid`, and `headRefOid` from step 1. The first check confirms the merge commit is in `origin/main`. The second confirms the local feature branch points to the exact commit GitHub reviewed and merged. If either check fails, keep the branch and inspect the difference before deleting anything.

   ```bash
   BRANCH='YOUR_PR_SOURCE_BRANCH'
   MERGE_SHA='YOUR_PR_MERGE_COMMIT_SHA'
   PR_HEAD_SHA='YOUR_PR_HEAD_COMMIT_SHA'

   git merge-base --is-ancestor "$MERGE_SHA" origin/main &&
     test "$(git rev-parse --verify "refs/heads/$BRANCH")" = "$PR_HEAD_SHA" &&
     git branch -d -- "$BRANCH"
   ```

   If `git branch -d` reports the branch is not fully merged after a squash or rebase merge, rerun both checks before deleting it with the command below. If Git reports the branch is checked out in another worktree, check for local work there and switch it off that branch before retrying. [Git branch deletion](https://git-scm.com/docs/git-branch)

   ```bash
   git merge-base --is-ancestor "$MERGE_SHA" origin/main &&
     test "$(git rev-parse --verify "refs/heads/$BRANCH")" = "$PR_HEAD_SHA" &&
     git branch -D -- "$BRANCH"
   ```

## Keep credentials and private data out of Git

- Keep API keys, tokens, passwords, SSH private keys, and credential JSON outside the checkout. Use Cloud Shell authentication or user-based Application Default Credentials for local tools that need ADC. On Google Cloud, use an attached service account with least privilege. For future GitHub Actions that need Google Cloud access, use Workload Identity Federation. [Application Default Credentials](https://docs.cloud.google.com/docs/authentication/application-default-credentials) · [Workload Identity Federation for deployment pipelines](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
- Use placeholders such as `YOUR_PROJECT_ID` and synthetic data. Remove personal emails, internal project and billing identifiers, and sensitive URLs from notes, screenshots, terminal output, and PR descriptions. Share `.env.example` or `terraform.tfvars.example` only with placeholder values. Commit Terraform source and `.terraform.lock.hcl`. Keep real variable files, state, and saved plans private.
- When a lab introduces a local file type, check `.gitignore` in the same PR. Prefer narrow rules that preserve source files. Run `git check-ignore -v -- path/to/local-file` to see which rule applies and confirm any sanitized example remains visible to Git. Ignore rules apply to untracked files. [Git ignore documentation](https://git-scm.com/docs/gitignore)
- Review every staged diff and enable GitHub secret scanning and push protection where available. These checks cover supported patterns, so manual review also covers account details and other private data. [GitHub security settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-security-and-analysis-settings-for-your-repository)
- If you stage a secret, unstage it before committing. If you commit a secret, revoke or rotate it immediately and remove it from any affected history before pushing again. If it reached GitHub, follow GitHub’s removal guidance and coordinate any history rewrite with collaborators. [Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
