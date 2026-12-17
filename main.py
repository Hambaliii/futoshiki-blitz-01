import os
import sys

_PC = tuple(bin(i).count("1") for i in range(256))
_CACHE = {}


def _struct(n):
    st = _CACHE.get(n)
    if st is not None:
        return st
    peers = []
    peer_units = []
    for r in range(n):
        base = r * n
        for c in range(n):
            ps = []
            pu = []
            for cc in range(n):
                if cc != c:
                    ps.append(base + cc)
                    pu.append(r)
            for rr in range(n):
                if rr != r:
                    ps.append(rr * n + c)
                    pu.append(n + c)
            peers.append(tuple(ps))
            peer_units.append(tuple(pu))
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    cell_units = tuple((r, n + c) for r in range(n) for c in range(n))
    unit_mask = tuple((1 << r) | (1 << (n + c)) for r in range(n) for c in range(n))
    full = (1 << n) - 1
    gt_masks = tuple(full & ~((1 << k) - 1) for k in range(n + 2))
    lt_masks = tuple((1 << (k - 1)) - 1 if k >= 1 else 0 for k in range(n + 2))
    st = (tuple(peers), tuple(peer_units), tuple(units), unit_mask,
          cell_units, full, gt_masks, lt_masks)
    _CACHE[n] = st
    return st


def _solve_puzzle(n, givens, ineqs):
    peers, peer_units, units, unit_mask, cell_units, full, gt_masks, lt_masks = _struct(n)
    m = n * n
    nunits = 2 * n
    pc_tab = _PC
    dom = [0] * m
    for i in range(m):
        g = givens[i]
        dom[i] = (1 << (g - 1)) if g else full
    ineq_adj = [[] for _ in range(m)]
    for ei, (a, b) in enumerate(ineqs):
        ineq_adj[a].append((b, True, ei))
        ineq_adj[b].append((a, False, ei))
    ineq_adj = tuple(tuple(x) for x in ineq_adj)
    wu = [1] * nunits
    we = [1] * len(ineqs)

    def propagate(dom, seeds, dirty, peers=peers, peer_units=peer_units,
                  unit_mask=unit_mask, ineq_adj=ineq_adj, gt_masks=gt_masks,
                  lt_masks=lt_masks, wu=wu, we=we, m=m):
        stack = []
        inq = bytearray(m)
        for s in seeds:
            if not inq[s]:
                inq[s] = 1
                stack.append(s)
        while stack:
            c = stack.pop()
            inq[c] = 0
            d = dom[c]
            if d == 0:
                return (False, dirty)
            if d & (d - 1) == 0:
                bit = d
                ps = peers[c]
                pu = peer_units[c]
                for i in range(len(ps)):
                    p = ps[i]
                    pd = dom[p]
                    if pd & bit:
                        nd = pd ^ bit
                        if nd == 0:
                            wu[pu[i]] += 1
                            return (False, dirty)
                        dom[p] = nd
                        dirty |= unit_mask[p]
                        if not inq[p]:
                            inq[p] = 1
                            stack.append(p)
            adj = ineq_adj[c]
            if adj:
                gt_mask = gt_masks[(d & -d).bit_length()]
                lt_mask = lt_masks[d.bit_length()]
                for o, is_smaller, ei in adj:
                    od = dom[o]
                    nd = od & gt_mask if is_smaller else od & lt_mask
                    if nd != od:
                        if nd == 0:
                            we[ei] += 1
                            return (False, dirty)
                        dom[o] = nd
                        dirty |= unit_mask[o]
                        if not inq[o]:
                            inq[o] = 1
                            stack.append(o)
        return (True, dirty)

    def process_unit(dom, unit, changed, depth, pc_tab=pc_tab,
                     unit_mask=unit_mask, full=full, n=n):
        ds = [dom[c] for c in unit]
        once = 0
        twice = 0
        for d in ds:
            twice |= once & d
            once |= d
        if once != full:
            return (False, 0)
        singles = once & ~twice
        dirty_add = 0
        if singles:
            for i in range(n):
                d = ds[i]
                hs = d & singles
                if hs:
                    if hs & (hs - 1):
                        return (False, 0)
                    if d != hs:
                        c = unit[i]
                        dom[c] = hs
                        ds[i] = hs
                        changed.append(c)
                        dirty_add |= unit_mask[c]
        pairs = []
        small = []
        unassigned = 0
        for i in range(n):
            d = ds[i]
            pc = pc_tab[d]
            if pc > 1:
                unassigned += 1
                if pc == 2:
                    pairs.append((i, d))
                    small.append(i)
                elif pc == 3:
                    small.append(i)
        if unassigned <= 2:
            return (True, dirty_add)
        if pairs:
            npairs = len(pairs)
            for a in range(npairs):
                ia, da = pairs[a]
                first = True
                for b in range(a):
                    if pairs[b][1] == da:
                        first = False
                        break
                if not first:
                    continue
                cnt = 1
                ib = -1
                for b in range(a + 1, npairs):
                    if pairs[b][1] == da:
                        cnt += 1
                        if cnt == 2:
                            ib = pairs[b][0]
                        elif cnt > 2:
                            return (False, 0)
                if cnt == 2:
                    nda = ~da
                    for i in range(n):
                        if i == ia or i == ib:
                            continue
                        d = ds[i]
                        if d & da:
                            nd = d & nda
                            if nd == 0:
                                return (False, 0)
                            c = unit[i]
                            dom[c] = nd
                            ds[i] = nd
                            changed.append(c)
                            dirty_add |= unit_mask[c]
        if depth <= 1 and len(small) >= 3:
            cand = [(i, ds[i]) for i in range(n) if pc_tab[ds[i]] <= 3]
            lc = len(cand)
            if lc >= 3:
                for a in range(lc - 2):
                    ia, da = cand[a]
                    for b in range(a + 1, lc - 1):
                        ib, db = cand[b]
                        dab = da | db
                        if pc_tab[dab] > 3:
                            continue
                        for e in range(b + 1, lc):
                            ie, de = cand[e]
                            union = dab | de
                            if pc_tab[union] != 3:
                                continue
                            nunion = ~union
                            for i in range(n):
                                if i == ia or i == ib or i == ie:
                                    continue
                                d = ds[i]
                                if d & union:
                                    nd = d & nunion
                                    if nd == 0:
                                        return (False, 0)
                                    c = unit[i]
                                    dom[c] = nd
                                    ds[i] = nd
                                    changed.append(c)
                                    dirty_add |= unit_mask[c]
        return (True, dirty_add)

    def fixpoint(dom, seeds, depth, unit_mask=unit_mask, units=units, wu=wu):
        dirty = 0
        for s in seeds:
            dirty |= unit_mask[s]
        ok, dirty = propagate(dom, seeds, dirty)
        if not ok:
            return False
        while dirty:
            todo = dirty
            dirty = 0
            changed = []
            while todo:
                lsb = todo & -todo
                u = lsb.bit_length() - 1
                todo ^= lsb
                ok, dadd = process_unit(dom, units[u], changed, depth)
                if not ok:
                    wu[u] += 1
                    return False
                dirty |= dadd
            if not changed:
                return True
            ok, dirty = propagate(dom, changed, dirty)
            if not ok:
                return False
        return True

    def search(dom, depth):
        best_cell = -1
        best_pc = 100
        best_ratio = 1e30
        for c in range(m):
            d = dom[c]
            pc = pc_tab[d]
            if pc >= 2:
                u0, u1 = cell_units[c]
                wd = wu[u0] + wu[u1]
                for o, _s, ei in ineq_adj[c]:
                    od = dom[o]
                    if od & (od - 1):
                        wd += we[ei]
                ratio = pc / wd
                if ratio < best_ratio or (ratio == best_ratio and pc < best_pc):
                    best_ratio = ratio
                    best_pc = pc
                    best_cell = c
        if best_cell < 0:
            return dom
        uv_unit = -1
        uv_bit = 0
        uv_count = 100
        if best_pc > 2:
            for ui in range(nunits):
                unit = units[ui]
                ge = [0] * (best_pc + 1)
                for cell in unit:
                    d = dom[cell]
                    for k in range(best_pc, 1, -1):
                        ge[k] |= ge[k - 1] & d
                    ge[1] |= d
                if ge[1] != full:
                    return None
                for k in range(2, best_pc):
                    mask = ge[k] & ~ge[k + 1]
                    if mask:
                        if k < uv_count:
                            uv_count = k
                            uv_unit = ui
                            uv_bit = mask & -mask
                        break
                if uv_count == 2:
                    break
        if uv_unit >= 0 and uv_count < best_pc:
            scored = []
            for cell in units[uv_unit]:
                d = dom[cell]
                if d & uv_bit and d & (d - 1):
                    score = 0
                    for p in peers[cell]:
                        if dom[p] & uv_bit:
                            score += 1
                    scored.append((score, cell))
            scored.sort()
            for _score, cell in scored:
                dom2 = dom[:]
                dom2[cell] = uv_bit
                if fixpoint(dom2, (cell,), depth + 1):
                    res = search(dom2, depth + 1)
                    if res is not None:
                        return res
            return None
        c = best_cell
        cands = []
        dd = dom[c]
        while dd:
            b = dd & -dd
            dd ^= b
            dom2 = dom[:]
            dom2[c] = b
            if fixpoint(dom2, (c,), depth + 1):
                impact = sum(map(pc_tab.__getitem__, dom2))
                cands.append((impact, dom2))
        cands.sort(key=lambda t: t[0])
        for _impact, dom2 in cands:
            res = search(dom2, depth + 1)
            if res is not None:
                return res
        return None

    if not fixpoint(dom, range(m), 0):
        return None
    sol = search(dom, 0)
    if sol is None:
        return None
    return [sol[i].bit_length() for i in range(m)]


def solve_bytes(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    t = nums[0]
    total = len(nums)
    p = 1
    out_lines = []
    for _ in range(t):
        if p + 1 >= total:
            break
        n = nums[p]
        k = nums[p + 1]
        p += 2
        m = n * n
        givens = nums[p:p + m]
        p += m
        if len(givens) < m:
            givens = givens + [0] * (m - len(givens))
        ineqs = []
        for _i in range(k):
            if p + 3 >= total:
                break
            r1 = nums[p]
            c1 = nums[p + 1]
            r2 = nums[p + 2]
            c2 = nums[p + 3]
            p += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        vals = _solve_puzzle(n, givens, ineqs)
        if vals is None:
            vals = givens
        for r in range(n):
            base = r * n
            out_lines.append(" ".join(str(vals[base + c]) for c in range(n)))
    if not out_lines:
        return ""
    return "\n".join(out_lines) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = os.listdir(in_dir)
    except OSError:
        names = []
    cands = sorted(x for x in names if x.endswith(".in"))
    if cands:
        in_name = cands[0]
        with open(os.path.join(in_dir, in_name), "rb") as f:
            data = f.read()
        out = solve_bytes(data)
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            pass
        out_path = os.path.join(out_dir, in_name[:-3] + ".out")
        with open(out_path, "wb") as f:
            f.write(out.encode())
    else:
        data = sys.stdin.buffer.read()
        out = solve_bytes(data)
        sys.stdout.buffer.write(out.encode())


if __name__ == "__main__":
    main()
