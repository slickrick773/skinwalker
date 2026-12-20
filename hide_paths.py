"""PlatformIO pre-script: keep the builder's own folders out of the image, and tell it which commit it is.

The framework's diagnostics put __FILE__ in the firmware, and that is a whole path.

SKINWALKER_BUILD is the short commit, with a plus sign when tracked files had changes not committed. The
firmware carries it in a mark the flasher reads before writing (web/checks.mjs, tools/web_site.py).
"""
import os
import subprocess

Import("env")  # noqa: F821  (PlatformIO supplies it)
for directory, label in ((os.path.expanduser("~"), "build-home"),
                         (env.subst("$PROJECT_PACKAGES_DIR"), "packages"),  # noqa: F821
                         (os.path.realpath(os.path.join(env.subst("$PROJECT_DIR"), "..")), "workspace")):  # noqa: F821
    directory = os.path.realpath(directory)
    if directory != os.path.sep:
        env.Append(CCFLAGS=["-ffile-prefix-map=" + directory + "=" + label])  # noqa: F821
try:
    here = env.subst("$PROJECT_DIR")  # noqa: F821
    commit = subprocess.check_output(["git", "-C", here, "rev-parse", "--short=7", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", here, "status", "--porcelain", "--untracked-files=no"], text=True).strip()
    build = commit.upper() + ("+" if dirty else "")
except Exception:
    build = "UNKNOWN"
env.Append(CPPDEFINES=[("SKINWALKER_BUILD", '\\"%s\\"' % build)])  # noqa: F821
print("skinwalker build: %s" % build)
