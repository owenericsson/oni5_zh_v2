"""Static ROM addresses for the original 256 KiB MBC1 cartridge only."""

from typing import NamedTuple

BANK_SIZE = 0x4000
ROM_SIZE = 16 * BANK_SIZE


class Address(NamedTuple):
    bank: int
    cpu: int


def _check(name: str, value: int, limit: int) -> None:
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError(f"{name} must be an integer in 0..{limit - 1:#x}, got {value!r}")


def from_offset(offset: int, *, mirror: bool = False) -> Address:
    """Prefer the canonical address unless the high alias was requested."""
    _check("offset", offset, ROM_SIZE)
    bank, index = divmod(offset, BANK_SIZE)
    if mirror:
        bank += 16
    return Address(bank, index + (BANK_SIZE if bank else 0))


def to_offset(bank: int, cpu: int) -> int:
    """Resolve logical bank:CPU. Logical 00 is fixed; 10 is its ROMX mirror."""
    _check("logical bank", bank, 32)
    _check("CPU address", cpu, 2 * BANK_SIZE)
    if (bank == 0) != (cpu < BANK_SIZE):
        raise ValueError(f"wrong ROM window for {bank:02X}:{cpu:04X}")
    return (bank & 0x0F) * BANK_SIZE + cpu % BANK_SIZE


def selected_bank(register: int) -> int:
    """Resolve the five-bit ROMX selector BEFORE masking to physical capacity."""
    _check("five-bit selector", register, 32)
    return register or 1


def address_table() -> str:
    rows = ["logical_bank,cpu_first,cpu_last,physical_bank,offset_first,offset_last,selectors"]
    for bank in range(32):
        start = 0 if bank == 0 else BANK_SIZE
        end = start + BANK_SIZE - 1
        first = to_offset(bank, start)
        selectors = "|".join(f"{r:02X}" for r in range(32) if selected_bank(r) == bank)
        rows.append(f"{bank:02X},{start:04X},{end:04X},{first // BANK_SIZE:02X},"
                    f"{first:05X},{to_offset(bank, end):05X},{selectors}")
    return "\n".join(rows)
