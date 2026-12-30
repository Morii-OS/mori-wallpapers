cmake_minimum_required(VERSION 3.16)

# No languages, because there is nothing to compile. This repository installs pictures:
# sources/CMakeLists.txt and avatars/CMakeLists.txt are install(FILES) lines and a list of
# rasters, and that is the whole build.
#
# project() defaults to C and CXX, which means CMake probes for a compiler before it installs
# anything, and the job that checks the manifest against the installed set installs only cmake,
# librsvg and imagemagick. Run 52684368647 therefore died on
#
#   CMake Error: CMAKE_C_COMPILER not set, after EnableLanguage
#
# - the check could not run at all, which is worse than a check that fails, because nothing
# distinguishes "the archive is wrong" from "the checker could not start". Naming no languages is
# both the truth about what a wallpaper package is and the reason a host with no toolchain can
# still build it. A build program is still needed, because CMake's generator asks for one before
# project() is read; that is now installed by the job.
project(cutefish-wallpapers NONE)

add_subdirectory(sources)
add_subdirectory(avatars)
