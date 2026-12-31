cmake_minimum_required(VERSION 3.5)
# No languages, as in the top-level CMakeLists.txt, and this one is the file that actually
# mattered: a nested project() re-applies CMake's default - C and CXX - to its own scope, so
# naming none at the top and then calling project() here still made the configure ask for a
# compiler. Run 52705578293 failed on exactly this line's effect after the top-level fix, which
# is the difference between a check that was read and one that was run.
project(unsplash-wallpapers NONE)

set(BACKGROUNDS
	default.jpg
	wallpaper-1.jpg
	wallpaper-2.jpg
	wallpaper-3.jpg
	wallpaper-4.jpg
	wallpaper-5.jpg
	wallpaper-6.jpg
	wallpaper-7.jpg
	wallpaper-8.jpg
	wallpaper-9.jpg
	wallpaper-10.jpg
	wallpaper-11.jpg
)

# The concept set: twelve designs, each shipped twice so light and dark mode are two
# deliberate pictures rather than one picture with a filter over it. The names carry the variant
# because the installed directory is flat and the theme service resolves a concept by id.
# PNG, at the size and in the fields docs/IDENTITY.md names for wallpapers; the twelve
# third-party photographs above stay JPEG because they arrived that way and re-encoding a
# photograph to buy nothing is not a change.
set(CONCEPTS
	bloom-drift-light.png
	bloom-drift-dark.png
	petal-meadow-light.png
	petal-meadow-dark.png
	fold-horizon-light.png
	fold-horizon-dark.png
	meridian-rings-light.png
	meridian-rings-dark.png
	strata-light.png
	strata-dark.png
	bloom-aperture-light.png
	bloom-aperture-dark.png
	tide-light.png
	tide-dark.png
	lattice-light.png
	lattice-dark.png
	night-bloom-light.png
	night-bloom-dark.png
	quiet-centre-light.png
	quiet-centre-dark.png
	petal-orbit-light.png
	petal-orbit-dark.png
	fold-split-light.png
	fold-split-dark.png
)

install(FILES ${BACKGROUNDS} ${CONCEPTS} DESTINATION /usr/share/backgrounds/cutefishos)

# The concept catalogue is what lets the shell ask "which pair belongs to bloom-drift?" instead of
# guessing from filenames. It installs beside the rasters it names.
install(FILES ${CMAKE_CURRENT_SOURCE_DIR}/../metadata/wallpapers.json
	DESTINATION /usr/share/backgrounds/cutefishos)
