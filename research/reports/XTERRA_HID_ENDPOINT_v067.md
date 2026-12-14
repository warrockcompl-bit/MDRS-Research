> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.67 — concrete HID endpoint (2026-11-29)

Base v0.66; PROJECT_RULES.md retained. Original EXE SHA-256 6b4aa573cf85cd9387e84c8e0a9299c832e22d743a51ebc221fcf4b3b252907d. No execution or hardware interaction.

## Evidence delta
The actual Windows HID transmit endpoint is identified independently of the unresolved Qt event consumer. PE export address for `hid_write` is 0x16da320. A direct caller is part of the `mlsw::muppet::UsbHidEndpoint` template, as proven by its RTTI/vtable entry. It moves buffer data, zero-fills a remainder and calls `hid_write`. The latter calls Windows `WriteFile` and `GetOverlappedResult`; one length-adjustment path copies the input and zero-fills a remainder before the same write. No payload decryption or decompression was observed in these bounded functions. The imported memory routines are verified, not guessed from names.

## Evidence scope
This establishes an actual host HID output implementation, not merely an exported symbol. It does NOT establish that the specific Control Pod queue analyzed in v0.65–66 feeds this endpoint, actual wire bytes, exact USB descriptors, or the device-side decoder. No signature policy, executable DSP recovery or modified firmware acceptance is established. Avoid treating transport padding as an inner image transformation. No ranking or DSP changes. Stop repeating standard Qt/HID library analysis; any further static work should resolve the outstanding application-level connection, or obtain distinct evidence about the inner image format.

## Reproducibility
Use exact EXE, existing updater_pe.PE and GNU objdump -d -Mintel. Three bounded instruction windows, 12 checked instructions, six import bindings, four export/RTTI checks. These are static witnesses, not runtime tests.

- PE exports: hid_write VA 0x16da320.
- Vtable slot 0x265fa30 = 0x1223660; RTTI pointer 0x265fa24 = 0x2632cd8; type name via pointer at 0x2632cdc: N4mlsw6muppet14UsbHidEndpointILh64ELh0EEE.
- Import table RVAs: 0x22ff514 WriteFile, 0x22ff2f0 GetOverlappedResult, 0x22ff2c0 GetLastError, 0x22ff6e0 memcpy, 0x22ff6e4 memmove, 0x22ff6e8 memset.
- Window 0x1223660–0x1223780: 0x12236bc call 0xb5f8c0; 0x12236eb call 0xb5f8b8; 0x122370a call 0x16da320; 0x122370f test eax,eax.
- Window 0x16da320–0x16da430: 0x16da384 call [0x26ff514]; 0x16da391 call [0x26ff2c0]; 0x16da3b7 call [0x26ff2f0]; 0x16da409 call 0xb5f8c8; 0x16da426 call 0xb5f8b8.
- Window 0xb5f8b8–0xb5f8d0: 0xb5f8b8 jmp [0x26ff6e8]; 0xb5f8c0 jmp [0x26ff6e4]; 0xb5f8c8 jmp [0x26ff6e0].

Documentation-only delta. Earlier code and tests retained.
