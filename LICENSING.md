# Licensing

This repository uses three licenses, one per content type:

| Content | License | Full text |
|---|---|---|
| Hardware: schematics, PCB, mechanical design, fabrication data | CERN-OHL-S-2.0 | [`LICENSE`](LICENSE) |
| Firmware and host-side test/measurement code | Apache-2.0 | [`LICENSE-APACHE`](LICENSE-APACHE) |
| Documentation, images, measurement reports | CC-BY-SA-4.0 | [`LICENSE-CC-BY-SA`](LICENSE-CC-BY-SA) |

SPDX identifiers:

- Hardware: `CERN-OHL-S-2.0`
- Firmware: `Apache-2.0`
- Documentation: `CC-BY-SA-4.0`

## What this means

- You may study, build, modify, and sell hardware based on this design, but
  derivative hardware must be released under the same CERN-OHL-S-2.0 terms.
- Firmware may be used in commercial products under Apache-2.0, including its
  patent grant and attribution requirements.
- Documentation may be shared and adapted with attribution and share-alike.

## Trademarks

The project name, logo, and branding are **not** licensed under the licenses
above. You may accurately describe a design as "based on EdgeConix Amplifier",
but you may not imply it is an official product or use the project name/logo in
a way that misleads users.

## Safety and compliance

These licenses do not certify safety, EMC, or fitness for any purpose. The
design is a DIY/open-hardware project. Builders and commercial sellers are
responsible for assembly safety, testing, and any required certification.

- v1 uses a 24V SELV external supply; it does not process mains on-board.
- 24V DC can still deliver high current. Use fuses, reverse-polarity
  protection, and speaker protection.
- Do not claim CE/FCC/UL certification unless you have actually obtained it.

## Third-party content

Third-party symbol/footprint/SPICE models, fonts, and libraries keep their own
licenses. Record them here when added. Do not copy models or libraries whose
licenses are incompatible with this project.
