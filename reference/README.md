# The published turbine

`iea15.json` holds the numbers of the IEA 15 megawatt reference turbine that everything here starts from. `extract.py` read them out of the files in `iea15/`, which are unchanged copies from <https://github.com/IEAWindSystems/IEA-15-240-RWT> at commit `28ae083f6e4d2e2e4ea35ac9100fcab104940484`, under Apache-2.0 (`iea15/LICENSE`).

One of the files it read is not here: the workbook `IEA-15-240-RWT_tabular.xlsx`, because its hidden properties carry the folder name of the person who saved it. You need it only to run `extract.py` again. `../rebuild.sh` uses the stored `iea15.json` when it is missing. To fetch it:

```
curl -L -o iea15/IEA-15-240-RWT_tabular.xlsx https://raw.githubusercontent.com/IEAWindSystems/IEA-15-240-RWT/28ae083f6e4d2e2e4ea35ac9100fcab104940484/Documentation/IEA-15-240-RWT_tabular.xlsx
```

It has 158,491 bytes and the SHA-256 `9ed6ee219a97c443d0b900498e3ef4fefa12d855d9a7c9e4c5b9bc0702b9078a`.
