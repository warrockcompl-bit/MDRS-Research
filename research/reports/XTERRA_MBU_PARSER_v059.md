> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.59 — distinguish MBU-named catalog parser from inner image decoder

Input: original X-Terra Pro updater, SHA-256 `6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d`. Base v0.58 CRC verified. Static-only delta.

## Evidence
- RTTI identifies `MbuFirmwareFileParser<...>` and `MbuAndAuroraFirmwareFileParser<...>` at vtable address points 0x265f254 and 0x265f7a4. Their third entries point to 0x11d91c0 and 0x1202630 respectively. The latter calls the former and a second parser/helper (0x11eb520). This establishes a direct relationship between those parser routines.
- The first routine forwards its input file argument to a constructor/helper at 0x1221860, which assigns a vtable resolving to `mlsw::mlbv3::QFileSource`, opens a QFile in read-only mode and, on success, passes the source to 0x12203b0. The same first routine enumerates 16-byte entries through 0x121fd30 and compares a returned value against a context field. Its error path contains the exact literal `Failed to load MLB for parsing:`. These facts support an outer MLB/catalog parsing role; class name alone does not identify a decoder for the opaque inner cp.mbu image.
- `cp.mbu` is referenced when constructing a temporary name at 0x11ec2a6. A raw search for its absolute address in .text returns one occurrence, at 0x11ec2a9 (immediate operand of that instruction). This does NOT exclude indirect references, dynamically constructed names, other encodings or additional readers. No proof of the staged file's byte identity at transfer.
- No new inner decoder, signing policy or executable DSP recovered. The inspected named parsers are not evidence of a separate inner decoder. Do not repeat analysis of these catalog methods unless a new downstream reference is found. Next gate: trace actual file ownership/transfer consumer or obtain passive device trace; do not assume absence of decoder anywhere in EXE.

## Reproduction
GNU objdump -d -Mintel --no-show-raw-insn on exact input; use crypto_trace.disassemble for bounded windows, updater_pe.PE and dataflow_trace.rtti_name for types. Exact instruction witnesses:
- `0x11d929e`: `call 0x1221a50`
- `0x11d92a3`: `mov eax,DWORD PTR [ebp+0xc]`
- `0x11d92b6`: `mov DWORD PTR [esp],eax`
- `0x11d92b9`: `call 0x1221860`
- `0x11d9357`: `call 0x121fd30`
- `0x11d937a`: `call 0x1575470`
- `0x11d9391`: `cmp eax,DWORD PTR [ebx]`
- `0x11d9730`: `mov DWORD PTR [esp],0x1796450`
- `0x12218a2`: `mov DWORD PTR [eax],0x265f934`
- `0x12218c2`: `call 0x122c2c0`
- `0x12218e1`: `mov DWORD PTR [esp],0x1`
- `0x12218f2`: `call 0x122a970`
- `0x12218fc`: `je 0x1221962`
- `0x1221914`: `call 0x12203b0`
- `0x120267c`: `call 0x11d91c0`
- `0x120269e`: `call 0x11eb520`
- `0x11ec2a6`: `mov DWORD PTR [esp],0x1795fe0`

Validation: 17/17 instruction witnesses, 3/3 RTTI checks, 2/2 vtable slot checks, 2/2 string checks, 1/1 raw reference scan. Prior source and tests unchanged; no runtime test. No vendor file changed or executed.
