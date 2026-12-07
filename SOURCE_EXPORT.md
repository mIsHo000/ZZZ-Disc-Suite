# Local build and public releases

`Build_Beta.bat` builds locally. `Export_Source.bat` creates a source-only ZIP using `SOURCE_FILES.txt` and does not upload anything. The source list deliberately excludes build files, signing material, logs and user data. `Prepare_GitHub_Release.bat` is a separate maintainer helper: it checks local audit evidence, asks before pushing public source, then creates a draft pre-release. Publishing the draft is a manual action. Never overwrite an existing published version. Source availability does not imply a source-code license grant.
