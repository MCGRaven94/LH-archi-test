# Build Lighthouse + Archipelago for Windows (GitHub Actions)

Lighthouse's Windows build needs Visual Studio (MSVC) and vcpkg, which can't run on Linux, so this kit lets GitHub's own
Windows machines build it with the same commands Lighthouse's official CI uses.

1. Create a new **private or public GitHub repository** and upload everything in this folder (keep the
   `.github/workflows` path and the `.gitattributes` file).
2. Open the repository's **Actions** tab, choose **Build Lighthouse + Archipelago (Windows)**, and click **Run workflow**.
3. When it finishes (this will take a while: Torch and then the full Windows build), download the artifact
   **Lighthouse-Archipelago-windows**. It's a complete Lighthouse folder; follow `ARCHIPELAGO_SETUP.txt` inside it.

**Status: this workflow has not been run.** I couldn't run GitHub Actions or Windows/MSVC from where I work. It mirrors
Lighthouse's own workflow step for step, and the patch itself was verified to apply cleanly to the pinned commit and to
compile and link on Linux, but the Windows build is unproven. If a step fails, the log will say which; the most
likely causes are a changed Lighthouse dependency or an MSVC-only compile error in the module (it was only compiled with GCC).
