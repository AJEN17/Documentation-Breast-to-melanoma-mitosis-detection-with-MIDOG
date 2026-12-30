# Upload this repository to GitHub

[Start with the README](README.md) · [What was checked](docs/validation.md) · [Image credits](images/ATTRIBUTION.md)

## Updating this existing repository

Work in a clone of this repository and use a documentation branch based on the current default branch. Stage only the reviewed public files. Run the checksum, validation and demo commands below, then inspect `git diff --cached` before committing. After the owner reviews the proposed update, push that branch and review its GitHub diff before any separate decision about merging. [GitHub’s branch push instructions](https://docs.github.com/en/get-started/using-git/pushing-commits-to-a-remote-repository)

## 1. Extract the ZIP for a new repository

In Finder, double-click `MIDOG_Research_GitHub_Ready.zip`. Open the extracted folder. You should see `README.md`, `RESULTS.md`, `EXPERIMENTS.md` and the `docs`, `images`, `results` and `scripts` folders. The README belongs at the top level of the GitHub repository.

Review the title, author credits and which results you want to share. Choose an original-material license only if you intend to grant those permissions. The included microscopy assets use their own CC BY 4.0 terms. [Image credits and terms](images/ATTRIBUTION.md)

## 2. Optional local verification

Open Terminal inside the extracted folder. To check the file hashes and run the portable examples, enter the following. The Python checks require Python 3.10 or newer.

```bash
/usr/bin/shasum -a 256 -c MANIFEST.sha256
python3 scripts/validate_docs.py
python3 scripts/demo.py
```

If you edit a file before uploading, its original hash will change. The manifest identifies the delivered snapshot.

## 3. Upload in a browser

1. Sign in to GitHub and [create a repository](https://github.com/new). Choose a name and the intended visibility. **Private** is useful for an initial review.
2. For the browser method, you can initialize the repository with a README to open the normal file view. Replace that starter README with the supplied file when you upload.
3. At the repository root, choose **Add file → Upload files**. Drag in the **contents of the extracted folder**. Preserve the `docs`, `images`, `results` and `scripts` folders. Finder hides `.gitignore` by default. Use Command–Shift–Period to show it for the upload.
4. Confirm that GitHub lists `README.md` at the root and shows paths such as `docs/dataset.md`. If your browser flattens a folder, use the Terminal method below.
5. Enter a commit message such as `Add MIDOG++ research documentation` and confirm the change.
6. Open the repository’s main page. Check the README pictures, the experiment links, the results table and the figure credits.

[GitHub’s current upload instructions](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)

## Terminal alternative on a Mac

For this method, start with a new **empty** GitHub repository. Open Terminal in the extracted folder and replace `OWNER/REPOSITORY` with the destination you own. Review the list of staged paths before committing. GitHub may prompt you to authenticate.

```bash
git init -b main
git add .gitignore MANIFEST.sha256 README.md RESULTS.md EXPERIMENTS.md GITHUB_UPLOAD_GUIDE.md docs images results scripts requirements-figures.txt
git diff --cached --name-only
git commit -m "Add MIDOG++ research documentation"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

If you initialize a remote with a starter README first, use the browser method or work in a clone of that repository. [GitHub’s guide to adding a local repository](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
