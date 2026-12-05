# Build Lighthouse + Archipelago r9 for Windows (GitHub Actions)

Lighthouse's Windows build needs Visual Studio (MSVC) and vcpkg, which can't run on Linux, so this kit lets GitHub's own
Windows machines build it with the same commands Lighthouse's official CI uses.

## First time
1. Create a GitHub repository. On its **main** branch, create `.github/workflows/build-windows-r9.yml` (Add file, Create new
   file, type that full path, paste the file's contents) and upload `lighthouse-archipelago.patch`, `enable_archipelago.py`,
   `ARCHIPELAGO_SETUP.txt` and `.gitattributes` to the repository root. **Choose "Commit directly to the main branch".**
2. Actions tab, choose **Build Lighthouse + Archipelago r9 (Windows)**, Run workflow, branch **main**.
3. Download the artifact **Lighthouse-Archipelago-windows-r9**.

## Updating an existing repo (read this if a build came out old)
* **Delete the old workflow file** `.github/workflows/build-windows.yml` (open it, trash-can icon) so it can't be run by
  mistake. The new one has a different name on purpose.
* **Replace** `lighthouse-archipelago.patch` in the repo root, again committing **directly to main**. GitHub's upload page
  defaults to *creating a new branch*; files on another branch are not used by a run on main.
* Open the run, then the job's first step **"Show which kit files this run is using"**. It prints the branch, the commit, the
  patch's SHA-256 and whether the patch contains `ARCHIPELAGO-MODULE-r9`. If that step is missing, you ran the old workflow.
  If the marker count is 0, the patch in the repo is old. The run then also stops with a message instead of building.
* Quick manual check: open `lighthouse-archipelago.patch` on GitHub and search it (Ctrl+F) for `ARCHIPELAGO-MODULE-r9`.
* In the build step **"Check the Archipelago module made it into the executable"** the log now prints three lines (a control string,
  the module string and the marker), so you can see the result even when it passes. On your PC, run `check_build.ps1`.

**Status: this workflow has never been run by me.** I can't run GitHub Actions or MSVC. It passes `actionlint`, and the patch
itself was compiled, linked and exercised on Linux, but an MSVC-only compile error is possible.
