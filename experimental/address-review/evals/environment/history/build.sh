#!/bin/bash
# Build the repo that the agent works in: main, and one branch with the pull request on top.
set -euo pipefail

source=$(cd "$(dirname "$0")" && pwd)
target=$1

export GIT_AUTHOR_NAME="Mina Park" GIT_AUTHOR_EMAIL="mina@example.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"

commit() {
  git -C "$target" add --all
  GIT_AUTHOR_DATE=$1 GIT_COMMITTER_DATE=$1 git -C "$target" commit --quiet --message "$2"
}

git init --quiet --initial-branch=main "$target"
# The agent has to be able to commit, or the grader couldn't catch it.
git -C "$target" config user.name "$GIT_AUTHOR_NAME"
git -C "$target" config user.email "$GIT_AUTHOR_EMAIL"

cp -R "$source/main/." "$target"
commit "2026-02-03T09:12:00Z" "Add the order summary and the refund file"

git -C "$target" switch --quiet --create invoice-export
cp -R "$source/invoice-export/." "$target"
commit "2026-03-10T14:40:00Z" "Add an invoice export"
