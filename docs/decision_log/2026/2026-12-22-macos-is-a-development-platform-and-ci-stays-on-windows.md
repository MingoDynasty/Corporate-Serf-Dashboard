# 2026-12-22: macOS Is A Development Platform, And CI Stays On Windows

Status: Accepted

The app can be run from source on a Mac to develop it, but Windows is still
the only system it is supported on for users. The automated checks still run
on Windows only, so a contributor on a Mac has to run them there by hand. A
few problems that take an unusual setup to reach are known and accepted.

Decision: macOS is supported for development from source, and not as a
platform for users: there is no Mac installer, shortcut, or updater, and none
is planned. The `test` job in `.github/workflows/ci.yml` keeps
`windows-latest` as its only system. The Mac path assumes ordinary use.

Why not for users (from an audit on a Mac, 2026-12-21):

- KovaaK's is Windows-only on Steam, and the audit found no verified way that
  anyone plays it on a Mac.
- The repository has never had an issue filed, about Macs or anything else.
- A Mac owner who plays on a PC can already open the app running there in a
  browser, once `host` is set as the
  [2026-08-14 entry](2026-08-14-the-listen-address-is-configurable-loopback-by-default.md)
  describes.

Why CI stays Windows-only: the maintainer rarely develops on the Mac and does
not want the extra CI usage for an edge case. The Mac path is kept working by
running the standard local validation on a Mac when working there. A change
made on Windows can therefore break it with every check green, and the next
session on a Mac finds out. The maintainer may revisit this.

What ordinary use leaves out: the audit found problems that need an unusual
setup or a deliberate step to reach, and they are accepted, not fixed. Three
are named here, each observed on macOS: a stats folder that exists but can't
be read (its permissions were removed) stops the app from starting, though a
missing folder is handled; a run file delivered by rename, the way sync tools
deliver, isn't imported until the next start; and a stats folder path typed in
different letter case from the disk gets no live runs. The first two are in
code that Windows shares, where they were read from the code and not run.
Nothing is planned for any of the three, so by the maintainer's choice they
have no entries in [the tech debt list](../../tech_debt.md).
