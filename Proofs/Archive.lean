import Std
set_option maxHeartbeats 4000000
set_option maxRecDepth 8192
namespace Storm.Archive
-- Integer nano-newton metres. ±1 unit per input is a numerical guard
-- around this *recorded statistic*, not a physical uncertainty estimate.
structure Record where
  id : Nat
  sim : Int
  raw : Int
  corrected : Int
  deriving DecidableEq

structure Method where
  turbine : Nat
  firstMs : Nat
  lastExclusiveMs : Nat
  windowMs : Nat
  simHz : Nat
  labHz : Nat
  rotateFastYaw : Bool
  deriving DecidableEq

def recorded : Method := ⟨1,30000,60000,100,2500,250,true⟩
def cost (r : Record) (fixed : Bool) := if fixed then r.corrected else r.raw
def error (x y : Record) (f : Bool) := x.sim - y.sim - (cost x f - cost y f)
def safe (xs : List Record) (f : Bool) (b : Int) : Bool :=
  xs.all fun x => xs.all fun y => decide (error x y f + 4 ≤ b)

def accepts (proposed : Method) (xs : List Record) (f : Bool) (b : Int) : Bool :=
  decide (proposed = recorded) && safe xs f b

theorem other_config (m : Method) (xs : List Record) (f : Bool) (b : Int)
    (h : m ≠ recorded) : accepts m xs f b = false := by simp [accepts,h]

theorem recorded_bound {m : Method} {xs : List Record} {f : Bool} {b : Int}
    (valid : accepts m xs f b = true) {x y : Record} (hx : x ∈ xs) (hy : y ∈ xs)
    (sx sy tx ty : Int) (a : sx ≤ x.sim+1) (c : y.sim-1 ≤ sy)
    (d : cost x f-1 ≤ tx) (e : ty ≤ cost y f+1) :
    m = recorded ∧ sx-sy-(tx-ty) ≤ b := by
  simp only [accepts,safe,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true] at valid
  have bound := valid.2 x hx y hy
  unfold error at bound
  exact ⟨valid.1, by omega⟩

def explicitPair (xs : List Record) (m : Method) (f : Bool) (b : Int) (i j : Nat) : Bool :=
  accepts m xs f b && xs.any (fun x => x.id == i) && xs.any (fun y => y.id == j) && (i != j)

def r129 : Record := ⟨129,631919394,1649425876,622532863⟩
def r130 : Record := ⟨130,614383157,1674901894,649198437⟩
def r131 : Record := ⟨131,568606492,1634264035,590895570⟩
def r132 : Record := ⟨132,688309591,1627576181,634099007⟩
def r133 : Record := ⟨133,643278865,1642766812,616148326⟩
def r134 : Record := ⟨134,639185081,1640637384,601410135⟩
def r135 : Record := ⟨135,732487471,1719086682,774877967⟩
def r136 : Record := ⟨136,668778097,1711888585,784419008⟩
def r137 : Record := ⟨137,690338012,1759338166,839324016⟩
def r138 : Record := ⟨138,777592000,1649962262,709634142⟩
def r139 : Record := ⟨139,762359308,1739321749,898425926⟩
def r140 : Record := ⟨140,622403366,1683200015,740254663⟩
def r141 : Record := ⟨141,567300634,1324861993,656432148⟩
def r592 : Record := ⟨592,195298628,193005458,173037469⟩
def r598 : Record := ⟨598,241962179,239565400,220217524⟩
def r604 : Record := ⟨604,317651691,215214685,206632372⟩
def r610 : Record := ⟨610,403876533,327984865,312732183⟩
def r616 : Record := ⟨616,515897160,481483841,418952844⟩
def r622 : Record := ⟨622,657500777,739121614,504276881⟩
def r628 : Record := ⟨628,764224441,959431461,541006877⟩
def r634 : Record := ⟨634,506516314,991764565,455354058⟩
def r640 : Record := ⟨640,409959433,1060189118,518224253⟩
def r646 : Record := ⟨646,607956700,484417104,407699445⟩
def r647 : Record := ⟨647,640183120,586319714,453528296⟩
def r648 : Record := ⟨648,650597686,690498394,464503541⟩
def r649 : Record := ⟨649,658329581,656693454,398031800⟩
def r650 : Record := ⟨650,652029543,686476783,479834510⟩
def r651 : Record := ⟨651,650418340,615010330,461342162⟩
def r652 : Record := ⟨652,605609028,543161377,464174257⟩
def r667 : Record := ⟨667,547218990,459467222,405280897⟩
def r668 : Record := ⟨668,567962543,547536073,413088306⟩
def r669 : Record := ⟨669,579706453,709021802,512691282⟩
def r670 : Record := ⟨670,586274972,795112362,527917785⟩
def r671 : Record := ⟨671,581169282,708366184,462877746⟩
def r672 : Record := ⟨672,568404644,640844485,494105233⟩
def r673 : Record := ⟨673,524557836,532726348,465330808⟩
def r681 : Record := ⟨681,534840851,511029608,454175426⟩
def r682 : Record := ⟨682,555514917,599800356,456294147⟩
def r683 : Record := ⟨683,561764468,682905902,464112632⟩
def r684 : Record := ⟨684,569131625,782548142,500954442⟩
def r685 : Record := ⟨685,571709269,738431480,505255198⟩
def r686 : Record := ⟨686,556049983,665750406,515863855⟩
def r687 : Record := ⟨687,518841605,552536983,487763986⟩
def r922 : Record := ⟨922,1633002339,2375174765,1724229602⟩
def r923 : Record := ⟨923,1624936213,2470274173,1819992753⟩
def r924 : Record := ⟨924,1529692528,2266231909,1599497666⟩
def r925 : Record := ⟨925,1438881964,2289519412,1641659032⟩
def r926 : Record := ⟨926,1354764729,2357796250,1554681959⟩
def r927 : Record := ⟨927,1292299912,2191719680,1470534835⟩
def r928 : Record := ⟨928,1293096175,2265949304,1503904340⟩
def r929 : Record := ⟨929,1229180125,2187911653,1423514353⟩
def r988 : Record := ⟨988,521688620,690556829,438459647⟩
def r989 : Record := ⟨989,619257267,792246494,578176529⟩
def r990 : Record := ⟨990,762982865,809214995,634785857⟩
def r991 : Record := ⟨991,868064140,943415707,786247065⟩
def r1034 : Record := ⟨1034,516005530,581016015,423253531⟩
def r1035 : Record := ⟨1035,681140563,614388702,475052653⟩
def r1036 : Record := ⟨1036,840374340,808791209,697329859⟩
def r1037 : Record := ⟨1037,1041129197,895095082,800833592⟩
def r1069 : Record := ⟨1069,552703517,736026913,448197114⟩
def r1081 : Record := ⟨1081,678562703,902812654,516898689⟩
def r1094 : Record := ⟨1094,851546253,914305794,626064286⟩
def r1106 : Record := ⟨1106,1017921587,1003509076,712751352⟩
def r1120 : Record := ⟨1120,1231316971,1105861550,845263966⟩
def r1126 : Record := ⟨1126,1434293732,1255208955,1049367631⟩
def r1131 : Record := ⟨1131,1631655888,1301059003,1151692117⟩
def r1134 : Record := ⟨1134,1824837722,1437232928,1289281484⟩
def r1139 : Record := ⟨1139,2052945729,1614835258,1464538015⟩
def r1141 : Record := ⟨1141,2246454242,1720932564,1604070306⟩
def excluded : List Record := [r592,r598,r604,r610,r616,r622,r628,r634,r640]
def g0 : List Record := [r129,r130,r131,r132,r133,r134,r135,r136,r137,r138,r139,r140,r141]
theorem bound_0_raw :
    accepts recorded g0 false 311438799 = true ∧
    error r141 r137 false + 4 = 311438799 := by decide +kernel
theorem bound_0_corrected :
    accepts recorded g0 true 216943866 = true ∧
    error r138 r137 true + 4 = 216943866 := by decide +kernel
def g1 : List Record := [r646,r647,r648,r649,r650,r651,r652]
theorem bound_1_raw :
    accepts recorded g1 false 163440308 = true ∧
    error r646 r648 false + 4 = 163440308 := by decide +kernel
theorem bound_1_corrected :
    accepts recorded g1 true 118863014 = true ∧
    error r649 r652 true + 4 = 118863014 := by decide +kernel
def g2 : List Record := [r667,r668,r669,r670,r671,r672,r673]
theorem bound_2_raw :
    accepts recorded g2 false 296589162 = true ∧
    error r667 r670 false + 4 = 296589162 := by decide +kernel
theorem bound_2_corrected :
    accepts recorded g2 true 96517054 = true ∧
    error r668 r670 true + 4 = 96517054 := by decide +kernel
def g3 : List Record := [r681,r682,r683,r684,r685,r686,r687]
theorem bound_3_raw :
    accepts recorded g3 false 237227764 = true ∧
    error r681 r684 false + 4 = 237227764 := by decide +kernel
theorem bound_3_corrected :
    accepts recorded g3 true 68143155 = true ∧
    error r682 r687 true + 4 = 68143155 := by decide +kernel
def g4 : List Record := [r922,r923,r924,r925,r926,r927,r928,r929]
theorem bound_4_raw :
    accepts recorded g4 false 266492144 = true ∧
    error r924 r926 false + 4 = 266492144 := by decide +kernel
theorem bound_4_corrected :
    accepts recorded g4 true 141003031 = true ∧
    error r924 r928 true + 4 = 141003031 := by decide +kernel
def g5 : List Record := [r988,r989,r990,r991]
theorem bound_5_raw :
    accepts recorded g5 false 126757101 = true ∧
    error r990 r989 false + 4 = 126757101 := by decide +kernel
theorem bound_5_corrected :
    accepts recorded g5 true 87116274 = true ∧
    error r990 r989 true + 4 = 87116274 := by decide +kernel
def g6 : List Record := [r1034,r1035,r1036,r1037]
theorem bound_6_raw :
    accepts recorded g6 false 211044604 = true ∧
    error r1037 r1034 false + 4 = 211044604 := by decide +kernel
theorem bound_6_corrected :
    accepts recorded g6 true 147543610 = true ∧
    error r1037 r1034 true + 4 = 147543610 := by decide +kernel
def g7 : List Record := [r1069,r1081,r1094,r1106,r1120,r1126,r1131,r1134,r1139,r1141]
theorem bound_7_raw :
    accepts recorded g7 false 749771633 = true ∧
    error r1141 r1081 false + 4 = 749771633 := by decide +kernel
theorem bound_7_corrected :
    accepts recorded g7 true 537877537 = true ∧
    error r1141 r1069 true + 4 = 537877537 := by decide +kernel
def sweeps := [g0,g1,g2,g3,g4,g5,g6,g7]
theorem membership :
    (sweeps.flatten ++ excluded).length = 69 ∧
    ((sweeps.flatten ++ excluded).map Record.id).Nodup ∧
    sweeps.flatten.length = 60 ∧
    (sweeps.map fun s => s.length * (s.length-1)).sum = 452 := by decide +kernel
theorem cannot_mix :
    explicitPair g5 recorded true 88000000 991 988 = true ∧
    explicitPair g5 recorded true 88000000 991 1034 = false ∧
    explicitPair g5 recorded true 88000000 988 988 = false := by decide +kernel
theorem counterexample :
    r138.sim - r140.sim - 2 > 127000000 ∧
    r138.raw - r140.raw + 2 < 0 ∧
    r138.corrected - r140.corrected + 2 < 0 ∧
    error r1035 r1034 true - 4 > 87100000 ∧
    error r1035 r1034 false - 4 > 127000000 := by decide +kernel
end Storm.Archive
#print axioms Storm.Archive.bound_0_raw
#print axioms Storm.Archive.bound_0_corrected
#print axioms Storm.Archive.bound_1_raw
#print axioms Storm.Archive.bound_1_corrected
#print axioms Storm.Archive.bound_2_raw
#print axioms Storm.Archive.bound_2_corrected
#print axioms Storm.Archive.bound_3_raw
#print axioms Storm.Archive.bound_3_corrected
#print axioms Storm.Archive.bound_4_raw
#print axioms Storm.Archive.bound_4_corrected
#print axioms Storm.Archive.bound_5_raw
#print axioms Storm.Archive.bound_5_corrected
#print axioms Storm.Archive.bound_6_raw
#print axioms Storm.Archive.bound_6_corrected
#print axioms Storm.Archive.bound_7_raw
#print axioms Storm.Archive.bound_7_corrected
#print axioms Storm.Archive.other_config
#print axioms Storm.Archive.recorded_bound
#print axioms Storm.Archive.membership
#print axioms Storm.Archive.cannot_mix
#print axioms Storm.Archive.counterexample
