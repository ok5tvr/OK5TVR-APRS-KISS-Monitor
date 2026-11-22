# KISS BBS — oprava příjmu krátkých AX.25 rámců

Neoficiální oprava aplikace KISS TNC pro UV-K1(8), sestavená ze zdrojů
[F4HWN](https://github.com/armel/uv-k1-k5v3-firmware-custom).
Jde o doplňkovou aplikaci `.app`, nikoli celý firmware radiostanice.

## Instalace (CZ)

1. Zkontroluj verzi firmwaru v radiostanici. Pro **Labs 6.3.0** použij
   `labs-v6.3.0/KISSBBS.app`; pro **Fusion 7.0.0** použij
   `fusion-v7.0.0/KISSBBS.app`. Jiné verze nejsou ověřené.
2. Přes správu aplikací v UV Studio nahraj příslušný `.app` do volného slotu.
   Původní KISS TNC si ponech pro návrat. Tento soubor nepatří do nástroje
   pro nahrávání celého firmwaru.
3. Na rádiu spusť novou aplikaci **KISS BBS** místo původní KISS TNC.
   Obnov USB připojení v monitoru, pokud bylo kvůli instalaci přerušeno.
4. Opravu použij na obou rádiích, pokud oba konce používají postiženou KISS TNC.
   Server potřebuje přijmout SABM, klient zase UA a další krátké odpovědi.
5. Nastav obě rádia na shodnou frekvenci a modemový režim. V nastavení monitoru
   zvol BBS a zapni server. Klient se musí připojovat na přesnou CALL včetně
   BBS SSID. Po pokusu o spojení sleduj řídicí rámce a stav relace.

Pouhé `git pull` monitoru chybu v rádiu neopraví. Jestli rádio neukazuje ani
RF příjem/signál, zkontroluj také frekvenci, modem a rádiovou cestu; tato
oprava řeší prokazatelné zahazování již demodulovaných rámců.

## Příčina a ověření

Původní `FRAME_MIN = 18` zahazuje platné 17bajtové RF rámce:
14 bajtů adres + 1 řídicí bajt + 2 bajty FCS. Týká se SABM, UA, RR, RNR,
REJ, DISC a DM bez opakovačů. Delší APRS pakety proto mohou fungovat,
zatímco přímé BBS spojení selže. Nová mez je 17; kontrola FCS zůstává zapnutá.
Hostitelská aplikace už přijímá odpovídající 15bajtové AX.25 rámce bez FCS.

U obou verzí bylo ověřeno:

- původní ARM sestavení je bitově shodné s oficiálním archivovaným `.app`;
- původní skutečný C demodulátor zahodí všech 14 testovaných krátkých rámců;
- opravený C demodulátor projde všemi 14 případy (7 typů × STD/RAW);
- vadné FCS a příliš krátké rámce zůstávají odmítnuty;
- všech 19 původních testů KISS TNC projde;
- ARM sestavení projde limitem 4 KiB a kontrolami hlavičky a CRC.

**Na skutečné radiostanici a přes RF zatím neověřeno.** Verze, zdrojové commity,
SHA-256 a velikosti sestavení jsou v `manifest.json`. Změny zdrojů jsou
v přiložených patchích; licence Apache-2.0 a původní NOTICE jsou přiložené.

## Rebuild / English

This unofficial app fixes rejection of valid 17-byte AX.25 control frames.
Choose the app matching your exact firmware version; install it through
UV Studio's app manager, then launch **KISS BBS** on each affected endpoint.
Keep the original app in another slot for rollback. Do not flash this file
as a full radio firmware image. Hardware/RF operation has not been tested.

Install host GCC, Python 3 and Arm GNU Toolchain 13.3.Rel1, placing its `bin`
directory on PATH. Clone the upstream repository separately, then run:

```sh
python rebuild.py v6.3.0 /path/to/clean/upstream
# or: python rebuild.py v7.0.0 /path/to/another/clean/upstream
```

The script requires the exact pinned source commit and a clean tracked tree,
applies the supplied patch, runs the actual C demodulator regression and all
upstream KISS tests, and builds `App/apps/kisstnc/KISSBBS.app`. It modifies
only that upstream checkout. Compare the result with `manifest.json`.
