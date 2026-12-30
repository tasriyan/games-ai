; The Windows installer. build.py passes VERSION, SOURCE (the built games) and OUTPUT.
Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"

!define APP "Games-AI"
!define FILES "games-ai-files"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"

Name "${APP}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\${APP}"
InstallDirRegKey HKCU "Software\${APP}" "InstallDir"
RequestExecutionLevel user      ; installs for the current user, so no administrator is asked for
ManifestDPIAware true
SetCompressor /SOLID lzma

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APP}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "${APP} installer"
VIAddVersionKey "LegalCopyright" "MIT License"

!define MUI_ICON "..\icons\games-ai.ico"
!define MUI_UNICON "..\icons\games-ai.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "This installs Minesweeper, Nine Moons, The Pigeon Yard, Thin Ice and Three Lies for you on this computer.$\r$\n$\r$\nPlease close any of these games that are open, then click Next."
!define MUI_FINISHPAGE_TEXT "The games are in your Start menu, in the ${APP} folder."

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\..\LICENSE"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; A running game holds its own program file, so it cannot be opened for writing.
!macro STOP_IF_RUNNING TITLE
    ${If} ${FileExists} "$INSTDIR\${TITLE}.exe"
        ClearErrors
        FileOpen $0 "$INSTDIR\${TITLE}.exe" a
        ${If} ${Errors}
            MessageBox MB_OK|MB_ICONEXCLAMATION "${TITLE} is open. Close its window, wait a few seconds and try again." /SD IDOK
            SetErrorLevel 2
            Abort "${TITLE} is open."
        ${EndIf}
        FileClose $0
    ${EndIf}
!macroend

!macro STOP_IF_ANY_RUNNING
    !insertmacro STOP_IF_RUNNING "Minesweeper"
    !insertmacro STOP_IF_RUNNING "Nine Moons"
    !insertmacro STOP_IF_RUNNING "The Pigeon Yard"
    !insertmacro STOP_IF_RUNNING "Thin Ice"
    !insertmacro STOP_IF_RUNNING "Three Lies"
!macroend

Section "The games" SecGames
    SectionIn RO
    !insertmacro STOP_IF_ANY_RUNNING
    RMDir /r "$INSTDIR\${FILES}"    ; libraries of an older version
    SetOutPath "$INSTDIR"
    File /r "${SOURCE}\*"
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    CreateDirectory "$SMPROGRAMS\${APP}"
    CreateShortcut "$SMPROGRAMS\${APP}\Minesweeper.lnk" "$INSTDIR\Minesweeper.exe"
    CreateShortcut "$SMPROGRAMS\${APP}\Nine Moons.lnk" "$INSTDIR\Nine Moons.exe"
    CreateShortcut "$SMPROGRAMS\${APP}\The Pigeon Yard.lnk" "$INSTDIR\The Pigeon Yard.exe"
    CreateShortcut "$SMPROGRAMS\${APP}\Thin Ice.lnk" "$INSTDIR\Thin Ice.exe"
    CreateShortcut "$SMPROGRAMS\${APP}\Three Lies.lnk" "$INSTDIR\Three Lies.exe"

    WriteRegStr HKCU "Software\${APP}" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${APP}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\Minesweeper.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegStr HKCU "${UNINSTALL_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
    ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "EstimatedSize" $0
SectionEnd

Section /o "Shortcuts on the desktop" SecDesktop
    CreateShortcut "$DESKTOP\Minesweeper.lnk" "$INSTDIR\Minesweeper.exe"
    CreateShortcut "$DESKTOP\Nine Moons.lnk" "$INSTDIR\Nine Moons.exe"
    CreateShortcut "$DESKTOP\The Pigeon Yard.lnk" "$INSTDIR\The Pigeon Yard.exe"
    CreateShortcut "$DESKTOP\Thin Ice.lnk" "$INSTDIR\Thin Ice.exe"
    CreateShortcut "$DESKTOP\Three Lies.lnk" "$INSTDIR\Three Lies.exe"
    WriteRegDWORD HKCU "Software\${APP}" "DesktopShortcuts" 1
SectionEnd

; Only what the installer put there is removed. The folder itself goes only if nothing else is in it,
; and the saves in %APPDATA%\Games-AI stay.
Section "Uninstall"
    !insertmacro STOP_IF_ANY_RUNNING
    RMDir /r "$INSTDIR\${FILES}"
    Delete "$INSTDIR\Minesweeper.exe"
    Delete "$INSTDIR\Nine Moons.exe"
    Delete "$INSTDIR\The Pigeon Yard.exe"
    Delete "$INSTDIR\Thin Ice.exe"
    Delete "$INSTDIR\Three Lies.exe"
    Delete "$INSTDIR\Uninstall.exe"
    SetOutPath "$TEMP"
    RMDir "$INSTDIR"

    Delete "$SMPROGRAMS\${APP}\Minesweeper.lnk"
    Delete "$SMPROGRAMS\${APP}\Nine Moons.lnk"
    Delete "$SMPROGRAMS\${APP}\The Pigeon Yard.lnk"
    Delete "$SMPROGRAMS\${APP}\Thin Ice.lnk"
    Delete "$SMPROGRAMS\${APP}\Three Lies.lnk"
    RMDir "$SMPROGRAMS\${APP}"

    ReadRegDWORD $0 HKCU "Software\${APP}" "DesktopShortcuts"
    ${If} $0 == 1
        Delete "$DESKTOP\Minesweeper.lnk"
        Delete "$DESKTOP\Nine Moons.lnk"
        Delete "$DESKTOP\The Pigeon Yard.lnk"
        Delete "$DESKTOP\Thin Ice.lnk"
        Delete "$DESKTOP\Three Lies.lnk"
    ${EndIf}
    DeleteRegKey HKCU "${UNINSTALL_KEY}"
    DeleteRegKey HKCU "Software\${APP}"
SectionEnd

LangString DescGames ${LANG_ENGLISH} "The five games, with shortcuts in the Start menu."
LangString DescDesktop ${LANG_ENGLISH} "A desktop shortcut for each game."
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${SecGames} $(DescGames)
    !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} $(DescDesktop)
!insertmacro MUI_FUNCTION_DESCRIPTION_END
