"""Day 62, problem 5: zero-copy cloning shares until it diverges.

A clone does not copy data: at clone time it shares the
source's micro-partitions, so a clone of a 480 GB table (model:
30,000 partitions x 16 MB) adds 0 GB of storage, where a full
copy adds 480 GB. Storage grows only where the clone (or the
source) modifies data and partitions diverge. After dev
modifies 3% of partitions (900), the clone's extra storage is
14.4 GB and total billed storage is 494.4 GB - 465.6 GB (97%)
less extra than a full copy. Modify everything and the saving
vanishes: divergence is the bill. That is why a dev clone of
prod is cheap on day one and why it does not stay free.
"""


def clone_report(conn):
    """(partitions, shared, diverged, extra GB, total GB)."""
    partitions, diverged, total_mb, diverged_mb = conn.execute("""
        SELECT COUNT(*), SUM(diverged_in_clone), SUM(size_mb),
               SUM(size_mb * diverged_in_clone)
        FROM micro_partitions""").fetchone()
    extra_gb = diverged_mb / 1000
    return (partitions, partitions - diverged, diverged,
            extra_gb, total_mb / 1000 + extra_gb)


def full_copy_extra_gb(conn):
    """Extra storage a full copy would add: the whole table."""
    return conn.execute(
        "SELECT SUM(size_mb) FROM micro_partitions"
    ).fetchone()[0] / 1000


def clone_saving(conn):
    """(GB saved vs full copy, percent of full-copy extra saved)."""
    _, _, _, extra_gb, _ = clone_report(conn)
    full = full_copy_extra_gb(conn)
    saved = full - extra_gb
    return saved, saved / full * 100
