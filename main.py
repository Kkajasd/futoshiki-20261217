"""Futoshiki solver: bitmask domains + queue-driven propagation.

Each cell's possible values are a bitmask.  A cell is queued for
propagation only when something another cell can react to changes:
it becomes a singleton (that value leaves its row and column) or its
minimum / maximum moves (inequality neighbours get their bounds
trimmed).  Row/column value counts are maintained incrementally, so
a value that has only one possible cell left in a row or column
(a hidden single) is forced in O(1) amortised time per removal.
Search branches on the cell minimising (remaining values) /
(1 + inequality degree), trying values whose row/column home counts
multiply to the smallest first; both orderings cut the node count
sharply on minimal-clue puzzles.  The small mask/count lists are
copied per node.
"""

import os
import sys

sys.setrecursionlimit(10000)

# Per-size static tables: row peers, column peers, row cells, column
# cells, and the row/column of every cell.
_TABLES = {}

# Mask lookups (domains fit in 8 bits): value of a lone bit, popcount,
# and the largest / smallest value present in a mask.
_BIT_VAL = [0] * 129
for _b in range(8):
    _BIT_VAL[1 << _b] = _b + 1
_POP = [bin(_i).count("1") for _i in range(256)]
_MAXV = [_i.bit_length() for _i in range(256)]
_MINV = [(_i & -_i).bit_length() if _i else 0 for _i in range(256)]


def tables(n):
    t = _TABLES.get(n)
    if t is None:
        rows = [list(range(r * n, r * n + n)) for r in range(n)]
        cols = [[r * n + c for r in range(n)] for c in range(n)]
        row_peers = []
        col_peers = []
        row_of = []
        col_of = []
        for r in range(n):
            for c in range(n):
                row_peers.append([r * n + x for x in range(n) if x != c])
                col_peers.append([x * n + c for x in range(n) if x != r])
                row_of.append(r)
                col_of.append(c)
        t = (rows, cols, row_peers, col_peers, row_of, col_of)
        _TABLES[n] = t
    return t


def solve_one(n, givens, edges):
    """Return the solved domain list (every mask a singleton)."""
    rows, cols, row_peers, col_peers, row_of, col_of = tables(n)
    m = n * n
    full = (1 << n) - 1

    # gt[a] = cells that must exceed a; lt[b] = cells below b.
    gt = [[] for _ in range(m)]
    lt = [[] for _ in range(m)]
    for a, b in edges:
        gt[a].append(b)
        lt[b].append(a)

    dom = [full] * m
    # rc[r*9+v] / cc[c*9+v]: how many cells in that row/column can
    # still take value v.  Start at n everywhere, then charge the
    # values each given rules out for its own cell.
    rc = [n] * (n * 9)
    cc = [n] * (n * 9)
    queue = []
    for i, v in enumerate(givens):
        if v:
            bit = 1 << (v - 1)
            dom[i] = bit
            queue.append(i)
            removed = full ^ bit
            r9 = row_of[i] * 9
            c9 = col_of[i] * 9
            while removed:
                b = removed & -removed
                removed ^= b
                w = b.bit_length()
                rc[r9 + w] -= 1
                cc[c9 + w] -= 1

    def propagate(dom, rc, cc, queue, force):
        """Propagate to a fixpoint; False on contradiction.

        queue holds cells whose singleton/bounds changed; force holds
        (cell, bit) hidden-single assignments still to apply.
        """
        inq = bytearray(m)
        for i in queue:
            inq[i] = 1

        def remove(p, removed, skip_row=False, skip_col=False):
            """Delete `removed` bits from cell p, updating counts.

            skip_row/skip_col mark the dimension in which the sole
            remaining home for the value is known to be the singleton
            that caused the removal, so no hidden-single scan is due.
            """
            old = dom[p]
            new = old & ~removed
            if not new:
                return False
            dom[p] = new
            r = row_of[p]
            c = col_of[p]
            r9 = r * 9
            c9 = c * 9
            bits = removed
            while bits:
                bit = bits & -bits
                bits ^= bit
                v = _BIT_VAL[bit]
                cnt = rc[r9 + v] - 1
                rc[r9 + v] = cnt
                if cnt == 0:
                    return False
                if cnt == 1 and not skip_row:
                    for j in rows[r]:
                        if dom[j] & bit:
                            if dom[j] != bit:
                                force.append((j, bit))
                            break
                cnt = cc[c9 + v] - 1
                cc[c9 + v] = cnt
                if cnt == 0:
                    return False
                if cnt == 1 and not skip_col:
                    for j in cols[c]:
                        if dom[j] & bit:
                            if dom[j] != bit:
                                force.append((j, bit))
                            break
            # Only a new singleton or a moved bound can affect others.
            if ((new & (new - 1)) == 0 or (new & -new) != (old & -old)
                    or _MAXV[new] != _MAXV[old]) and not inq[p]:
                inq[p] = 1
                queue.append(p)
            return True

        while queue or force:
            while force:
                j, bit = force.pop()
                mask = dom[j]
                if mask == bit:
                    continue
                if not mask & bit:
                    return False
                if not remove(j, mask ^ bit):
                    return False
            if not queue:
                break
            i = queue.pop()
            inq[i] = 0
            mask = dom[i]
            if not mask:
                return False
            if (mask & (mask - 1)) == 0:
                for p in row_peers[i]:
                    if dom[p] & mask:
                        if not remove(p, mask, skip_row=True):
                            return False
                for p in col_peers[i]:
                    if dom[p] & mask:
                        if not remove(p, mask, skip_col=True):
                            return False
                mask = dom[i]
                if not mask:
                    return False
            # Inequality bounds: neighbours above i must beat its
            # minimum; neighbours below i must stay under its maximum.
            mn = _MINV[mask]
            if mn > 1:
                forb = (1 << mn) - 1
                for b in gt[i]:
                    removed = dom[b] & forb
                    if removed and not remove(b, removed):
                        return False
            mx = _MAXV[mask]
            if mx < n:
                forb = full ^ ((1 << (mx - 1)) - 1)
                for a in lt[i]:
                    removed = dom[a] & forb
                    if removed and not remove(a, removed):
                        return False
        return True

    def search(dom, rc, cc):
        # Branch cell: fewest values per inequality constraint.
        best = -1
        best_mask = 0
        best_score = 99.0
        for i, mask in enumerate(dom):
            cnt = _POP[mask]
            if cnt > 1:
                score = cnt / (1 + len(gt[i]) + len(lt[i]))
                if score < best_score:
                    best = i
                    best_mask = mask
                    best_score = score
        if best < 0:
            return dom
        # Value order: the value with the fewest possible homes in
        # this row and column (smallest count product) first.
        r9 = row_of[best] * 9
        c9 = col_of[best] * 9
        bits = []
        mask = best_mask
        while mask:
            bit = mask & -mask
            mask ^= bit
            v = _BIT_VAL[bit]
            bits.append((rc[r9 + v] * cc[c9 + v], bit))
        bits.sort()
        for _, bit in bits:
            dom2 = dom[:]
            rc2 = rc[:]
            cc2 = cc[:]
            if propagate(dom2, rc2, cc2, [], [(best, bit)]):
                solved = search(dom2, rc2, cc2)
                if solved is not None:
                    return solved
        return None

    if not propagate(dom, rc, cc, queue, []):
        raise ValueError("unsolvable puzzle")
    solved = search(dom, rc, cc)
    if solved is None:
        raise ValueError("unsolvable puzzle")
    return solved


def solve_all(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    lines = []
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        m = n * n
        givens = nums[pos:pos + m]
        pos += m
        edges = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            edges.append((r1 * n + c1, r2 * n + c2))
        dom = solve_one(n, givens, edges)
        for r in range(n):
            base = r * n
            lines.append(" ".join(
                str(dom[base + c].bit_length()) for c in range(n)))
    return "\n".join(lines) + "\n"


def main():
    try:
        names = [x for x in os.listdir("/input") if x.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = sorted(names)[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        out = solve_all(data)
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + name[:-3] + ".out", "w") as f:
            f.write(out)
    else:
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.write(solve_all(data))


if __name__ == "__main__":
    main()
