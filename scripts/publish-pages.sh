#!/usr/bin/env bash
# Publish the public landing page (only) to GitHub Pages at https://<owner>.github.io/<repo>/.
# The dashboard needs the backend, so it is left out. Works on a throwaway copy.
set -euo pipefail

root="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
remote="$(git -C "$root" remote get-url origin)"
base="/$(basename "$remote" .git)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

mkdir -p "$work/app/app"
cd "$root/frontend"
cp -R components lib public package.json pnpm-lock.yaml tsconfig.json postcss.config.* "$work/app/"
cp -R app/layout.tsx app/page.tsx app/globals.css app/hero app/story "$work/app/app/"
cd "$work/app"
echo "export default { output: 'export', basePath: '$base', images: { unoptimized: true } };" > next.config.mjs
# Files from public/ are written as /name in the source; on Pages they live under the repository name.
grep -rlE '(/jaali|/grain|/torn|/wave|/brands/)' app | while read -r file; do
  sed -i.bak -E "s#url\(/#url($base/#g; s#\"/brands/#\"$base/brands/#g" "$file" && rm "$file.bak"
done

pnpm install --frozen-lockfile --prefer-offline
NEXT_TELEMETRY_DISABLED=1 pnpm build
touch out/.nojekyll # otherwise Pages drops the _next folder

# Add a commit on top of what is already published, never rewriting it.
if git ls-remote --exit-code --heads "$remote" gh-pages >/dev/null; then
  git clone -q --depth 1 --branch gh-pages "$remote" "$work/site"
else
  git init -q -b gh-pages "$work/site"
  git -C "$work/site" remote add origin "$remote"
fi
git -C "$work/site" rm -rqf --ignore-unmatch .
cp -R out/. "$work/site/"
git -C "$work/site" add -A
git -C "$work/site" diff --cached --quiet && { echo "Nothing changed."; exit 0; }
git -C "$work/site" commit -qm "Publish the landing page from $(git -C "$root" rev-parse --short HEAD)"
git -C "$work/site" push -q origin gh-pages
echo "Published. It goes live in a minute or two."
