# Versions

System: **@@VERSIONING_LABEL@@**

@@VERSION_RULES@@

## When the version changes
- Every successful build gets a new version. For work that is not software, a finished export counts as a build.
- A failed build keeps the old version. So does a rebuild when nothing changed.
- A version number is never reused or lowered.

## Where it is recorded
- `VERSION` holds the current version. A first value of 0 or "none" means nothing has been built yet.
- `README.md` shows it, and `CHANGELOG.md` lists what changed in each version, with its date.
- Every other file or document that shows it must be updated at the same time.

## Making a build
1. Write what changed under Unreleased in `CHANGELOG.md`, and run the project's checks.
2. Choose the next version, and write it everywhere it is recorded.
3. Build.
4. **If it worked,** move the Unreleased entries under a heading with the new version and today's date.
   **If it failed,** put the old version back.

If this project has `.agent/version.py`, it does steps 2 to 4:

```
python .agent/version.py                     show the version and check that every place agrees
python .agent/version.py @@VERSION_USAGE@@
```

For the second command, @@VERSION_USAGE_HELP@@. For a build made by hand in another program, use `bump`
in place of `build` and leave out the build command. Then run `record` if it worked, or `cancel` if it did not.

## A project that already had a version
Run `python .agent/version.py set VERSION` once with its current version. Then add each file that shows it, for example:

```
python .agent/version.py track README.md "Version: {version}"
```
