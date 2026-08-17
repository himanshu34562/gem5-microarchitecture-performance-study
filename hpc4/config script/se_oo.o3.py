#!/usr/bin/env python3
import m5
from m5.objects import *
import argparse, shlex, sys

# ---------------- Argument parsing ----------------
parser = argparse.ArgumentParser(description="gem5 OoO CPU + cache config")

# Cache parameters
parser.add_argument('--l1i_size', type=str, default='32kB')
parser.add_argument('--l1d_size', type=str, default='32kB')
parser.add_argument('--l2_size', type=str, default='256kB')
parser.add_argument('--l1i_assoc', type=int, default=2)
parser.add_argument('--l1d_assoc', type=int, default=2)
parser.add_argument('--l2_assoc', type=int, default=8)
parser.add_argument('--rp', type=str, default='LRURP',
                    help='Replacement policy (LRURP, RandomRP, FIFORP, etc.)')

# Workload
parser.add_argument('--cmd', type=str, default='./compute.x86')
parser.add_argument('--options', type=str, default='', help='Command-line options for binary')

# CPU parameters
parser.add_argument('--rob_size', type=int, default=192)
parser.add_argument('--fetch_width', type=int, default=8)
parser.add_argument('--decode_width', type=int, default=8)
parser.add_argument('--rename_width', type=int, default=8)
parser.add_argument('--issue_width', type=int, default=8)
parser.add_argument('--commit_width', type=int, default=8)

# Branch predictor / speculation
parser.add_argument('--branch_spec', type=str, choices=['enabled', 'disabled'], default='enabled')
parser.add_argument('--bp_type', type=str, default='TournamentBP',
                    help='Explicit BP class name (TournamentBP, BiModeBP, LTAGE, etc.)')
parser.add_argument('--branch-predictor', dest='branch_predictor', type=str, default=None,
                    help='Friendly BP name (bimodal, gshare, tournament, etc.)')

# Speculation + prefetch
parser.add_argument('--memdep', type=str, choices=['on','off'], default='off',
                    help='Enable/disable memory dependence speculation (dummy toggle here)')
parser.add_argument('--prefetcher', type=str, choices=['off','stride'], default='off',
                    help='Enable stride prefetcher or none')

# Runner passes this; we accept to avoid error
parser.add_argument('-r', type=int, default=1)

args = parser.parse_args()

# ---------------- Helpers ----------------
def lookup_class(name, default=None):
    """Find class in m5.objects by short or full name."""
    if not name:
        return default
    n = name.lower()
    mapping = {
        'tournament': 'TournamentBP',
        'bimodal': 'BiModeBP',
        'gshare': 'GShare',
        'ltage': 'LTAGE',
        'local': 'LocalBP',
        'lru': 'LRURP',
        'random': 'RandomRP',
        'fifo': 'FIFORP',
    }
    candidates = []
    if n in mapping: candidates.append(mapping[n])
    candidates += [name, name.capitalize()]
    for cand in candidates:
        cls = getattr(m5.objects, cand, None)
        if cls: return cls
    return default

# Replacement policy
rp_class = lookup_class(args.rp, default=LRURP)

# Branch predictor
bp_name = args.branch_predictor if args.branch_predictor else args.bp_type
bp_class = lookup_class(bp_name, default=TournamentBP)

# ---------------- Cache classes ----------------
class L1ICache(Cache):
    def __init__(self):
        super().__init__()
        self.size = args.l1i_size
        self.assoc = args.l1i_assoc
        self.tag_latency = 2
        self.data_latency = 2
        self.response_latency = 2
        self.mshrs = 4
        self.tgts_per_mshr = 20
        self.replacement_policy = rp_class()

class L1DCache(Cache):
    def __init__(self):
        super().__init__()
        self.size = args.l1d_size
        self.assoc = args.l1d_assoc
        self.tag_latency = 2
        self.data_latency = 2
        self.response_latency = 2
        self.mshrs = 4
        self.tgts_per_mshr = 20
        self.replacement_policy = rp_class()
        # Optional prefetcher
        if args.prefetcher == 'stride':
            self.prefetcher = StridePrefetcher()

class L2Cache(Cache):
    def __init__(self):
        super().__init__()
        self.size = args.l2_size
        self.assoc = args.l2_assoc
        self.tag_latency = 20
        self.data_latency = 20
        self.response_latency = 20
        self.mshrs = 20
        self.tgts_per_mshr = 12
        self.replacement_policy = rp_class()

# ---------------- System setup ----------------
system = System()
system.clk_domain = SrcClockDomain()
system.clk_domain.clock = '2GHz'
system.clk_domain.voltage_domain = VoltageDomain()
system.mem_mode = 'timing'
system.mem_ranges = [AddrRange('8GB')]

system.membus = SystemXBar()
system.l2bus = L2XBar()

# CPU
system.cpu = DerivO3CPU()
system.cpu.createInterruptController()
if hasattr(system.cpu, 'interrupts'):
    try:
        system.cpu.interrupts[0].pio = system.membus.mem_side_ports
        system.cpu.interrupts[0].int_requestor = system.membus.cpu_side_ports
        system.cpu.interrupts[0].int_responder = system.membus.mem_side_ports
    except Exception:
        pass

# OoO widths
try: system.cpu.numROBEntries = args.rob_size
except: pass
system.cpu.fetchWidth = args.fetch_width
system.cpu.decodeWidth = args.decode_width
system.cpu.renameWidth = args.rename_width
system.cpu.issueWidth = args.issue_width
system.cpu.commitWidth = args.commit_width

# Branch predictor
if args.branch_spec == 'enabled' and bp_class:
    try: system.cpu.branchPred = bp_class()
    except: system.cpu.branchPred = TournamentBP()
else:
    system.cpu.branchPred = None

# Caches
system.cpu.icache = L1ICache()
system.cpu.dcache = L1DCache()
system.l2cache = L2Cache()

# ---------------- Correct wiring ----------------
# CPU <-> L1
system.cpu.icache.cpu_side = system.cpu.icache_port
system.cpu.dcache.cpu_side = system.cpu.dcache_port

# L1 <-> L2 bus
system.cpu.icache.mem_side = system.l2bus.cpu_side_ports
system.cpu.dcache.mem_side = system.l2bus.cpu_side_ports

# L2 <-> L2 bus
system.l2cache.cpu_side = system.l2bus.mem_side_ports

# L2 <-> membus
system.l2cache.mem_side = system.membus.cpu_side_ports   # ✅ requestor→responder

# Memory controller
system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = DDR3_1600_8x8()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.port = system.membus.mem_side_ports      # ✅ requestor→responder

# System port
system.system_port = system.membus.cpu_side_ports

# ---------------- Workload ----------------
process = Process()
opts = shlex.split(args.options) if args.options else []
process.cmd = [args.cmd] + opts
system.cpu.workload = process
system.cpu.createThreads()
try:
    system.workload = SEWorkload.init_compatible(process.cmd[0])
except:
    pass

# ---------------- Run ----------------
root = Root(full_system=False, system=system)
m5.instantiate()
print("Starting simulation...")
exit_event = m5.simulate()
print(f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}")
