# Files for winget

Package files of Little Navmap 3.2.5 for the Windows Package Manager. They use the installer from the release page.

First version: Copy the folder `manifests` into a fork of [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs) and create a pull request there.
Check the files before with:

```
winget validate --manifest manifests\a\AlexanderBarthel\LittleNavmap\3.2.5
```

Later versions: Microsoft's tool [wingetcreate](https://github.com/microsoft/winget-create) can create the update from the address of the new installer.
Check `DisplayName`, `DisplayVersion`, `ReleaseDate` and the links to the release in the result, since they contain the version too.
