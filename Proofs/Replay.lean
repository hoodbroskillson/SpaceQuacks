import Proofs.Contract
import Proofs.Monitor
open Storm

/- This is an executable independent replay of exported integer records,
   separate from the kernel proofs. No floating-point arithmetic is used. -/
structure Total where
  n : Nat := 0
  both : Nat := 0
  neither : Nat := 0
  rescue : Nat := 0
  spoil : Nat := 0
  accepted : Nat := 0
  strikes : Nat := 0
  abortA : Nat := 0
  abortF : Nat := 0
  fitsA : Nat := 0
  fitsF : Nat := 0
  deriving Repr, DecidableEq

def addRow (t : Total) (a f enabled : Nat) : Total :=
  let x := a.testBit 0
  let y := f.testBit 0
  { n := t.n + 1
    both := t.both + bit (x && y)
    neither := t.neither + bit (!x && !y)
    rescue := t.rescue + bit (!x && y)
    spoil := t.spoil + bit (x && !y)
    accepted := t.accepted + enabled
    strikes := t.strikes + bit (a.testBit 1) + bit (f.testBit 1)
    abortA := t.abortA + bit (a.testBit 2)
    abortF := t.abortF + bit (f.testBit 2)
    fitsA := t.fitsA + bit (a.testBit 3)
    fitsF := t.fitsF + bit (f.testBit 3) }

def readNats (line : String) : IO (List Nat) := do
  match (line.splitOn " ").mapM String.toNat? with
  | some xs => return xs
  | none => throw <| IO.userError "Malformed number"

def enforce (b : Bool) (err : String) : IO Unit := do
  if !b then throw <| IO.userError err

def panel (path : System.FilePath) : IO Unit := do
  let rows ← IO.FS.lines path
  enforce (rows.size == 24576) "Wrong number of arrivals"
  let mut small : Total := {}
  let mut hard : Total := {}
  let mut ids : List Nat := []
  let mut seen : Std.HashSet Nat := {}
  for line in rows do
    match ← readNats line with
    | [i, role1, role2, key1, key2, raw, done, released, quality, g, usingF, a, f, equal, srcF] =>
      enforce (credited role1 role2 key1 key2 && srcF == 0) "Privileged or mismatched pair"
      enforce (!seen.contains key1) "Repeated history"
      seen := seen.insert key1
      enforce (a < 16 && f < 16 && equal ≤ 1) "Invalid outcome fields"
      let s : Stamp := ⟨(raw : Int)-1000,(done : Int)-1000,(released : Int)-1000,quality⟩
      enforce (g == group s && bit (eligible s 1 0) == usingF) "Gate and delivery mismatch"
      if usingF == 0 then enforce (a == f && equal == 1) "Off-gate divergence"
      ids := i :: ids
      if i < 12288 then small := addRow small a f usingF
      else hard := addRow hard a f usingF
    | _ => throw <| IO.userError "Invalid columns"
  enforce (manifest ids.reverse 24576) "Duplicate, missing or reordered course ID"
  enforce (decide (small = ⟨12288,12288,0,0,0,6453,0,0,0,12288,12288⟩)) "Ordinary tally changed"
  enforce (decide (hard = ⟨12288,11122,679,475,12,6378,0,20,20,11061,11274⟩)) "Hard tally changed"
  IO.println "Lean replay OK. 24576 complete unique pairs, 475 rescues, 12 spoils."

-- Exact integer binomial CDF numerator at a rational p/scale. The
-- recurrence is binomial(n,j)(p^j)((scale-p)^(n-j)). No factorials.
def cumulative (n k p : Nat) : Nat := Id.run do
  let mut term := (scale-p)^n
  let mut total := term
  for j in [:k] do
    term := (term*(n-j)*p)/((j+1)*(scale-p))
    total := total+term
  return total

def conservativeUpper (n k p : Nat) : Bool :=
  if p == scale then true else decide (360*cumulative n k p ≤ scale^n)
def conservativeLower (n k p : Nat) : Bool :=
  if p == 0 then true else decide (360*(scale^n - cumulative n (k-1) p) ≤ scale^n)

def checkBounds (c : Cert) : IO Unit := do
  enforce (conservativeLower c.inside c.rescue c.rescueL) "Lower rescue tail"
  enforce (conservativeUpper c.inside c.spoil c.spoilU) "Upper spoil tail"
  enforce (conservativeUpper (c.n-c.inside) c.outSpoil c.outsideU) "Outside spoil tail"
  enforce (conservativeUpper c.n (c.n-c.inside) c.alpha) "Band failure tail"
  enforce (conservativeUpper c.n c.strike c.strikeU) "Strike tail"
  enforce (conservativeUpper c.n c.abort c.abortU) "Abort tail"

structure Bins where
  cal : Nat := 0
  below : Nat := 0
  under : Nat := 0
  n : Nat := 0
  inside : Nat := 0
  rescue : Nat := 0
  spoil : Nat := 0
  outSpoil : Nat := 0
  strike : Nat := 0
  abort : Nat := 0

def bins (path : System.FilePath) : IO Unit := do
  let data ← IO.FS.lines path
  enforce (data.size == 32768) "Wrong split length"
  let cs := #[c3,c1,c2,c3]
  let mut t : Array Bins := #[{},{},{},{}]
  let mut i := 0
  for line in data do
    match ← readNats line with
    | [key,g,err,a,f,strike,abort] =>
      enforce (i == key && g < 4 && a ≤ 1 && f ≤ 1 && strike ≤ 1 && abort ≤ 1) "Invalid split row"
      let b := t[g]?.getD {}
      let rad := (cs[g]?.getD c3).radius
      let new := if i < 8192 then
          {b with cal := b.cal + 1, below := b.below + bit (err < rad), under := b.under + bit (err ≤ rad)}
        else
          {b with
           n := b.n+1, inside := b.inside + bit (err ≤ rad),
           rescue := b.rescue + bit (err ≤ rad && f > a),
           spoil := b.spoil + bit (err ≤ rad && a > f),
           outSpoil := b.outSpoil + bit (err > rad && a > f),
           strike := b.strike+strike, abort := b.abort+abort}
      t := t.set! g new
    | _ => throw <| IO.userError "Bad gate row"
    i := i+1
  for j in [1:4] do
    let c := cs[j]?.getD c3
    let b := t[j]?.getD {}
    enforce (b.cal == c.calN && b.n == c.n && b.inside == c.inside && b.rescue == c.rescue &&
      b.spoil == c.spoil && b.outSpoil == c.outSpoil && b.strike == c.strike && b.abort == c.abort)
      "Certificate counts mismatch"
    if c.n > 0 then
      enforce (b.below < rank b.cal && rank b.cal ≤ b.under) "Wrong rounded quantile"
      checkBounds c
    enforce (award c == (j == 1)) "Inconsistent gate"
  IO.println "Lean certificate OK. Ranks, denominators, exact binomial tail limits and decisions."

def watchPanel (path : System.FilePath) : IO Unit := do
  let rows ← IO.FS.lines path
  enforce (rows.size == 8192) "Wrong monitor size"
  let mut a : Total := {}
  let mut b : Total := {}
  let mut c : Total := {}
  let mut d : Total := {}
  let mut pilotF := 0
  let mut preview := 0
  let mut previewInv := 0
  let mut nextId := 0
  for line in rows do
    match ← readNats line with
    | [i,raw,done,released,quality,gate,ready,n,xx,yy,xy,pos,onN,onR,eqN,eqR,loc,f,w,u,fR,wR,uR] =>
      enforce (i == nextId) "Monitor ordering mismatch"
      nextId := nextId + 1
      let st : Stamp := ⟨(raw : Int)-1000,(done : Int)-1000,(released : Int)-1000,quality⟩
      enforce (gate == bit (eligible st 1 0)) "Monitor metadata mismatch"
      enforce ([ready,pos,onN,onR,eqN,eqR,loc,f,w,u,fR,wR,uR].all (· ≤ 1)) "Nonbinary monitor flag"
      enforce (n ≤ 20) "Monitor used too many ticks"
      let win : Guard.Window := ⟨n,xx,yy,xy,pos == 1⟩
      enforce (Guard.certain win == Guard.possible win) "Insufficient monitor rounding slack"
      let norm := Guard.allowed st (ready == 1) win false
      let rev := Guard.allowed st (ready == 1) win true
      enforce (bit norm == onN && bit rev == onR && !(norm && rev)) "Monitor acceptance mismatch"
      if !norm then enforce (eqN == 1 && loc == w) "Normal fallback diverged"
      if !rev then enforce (eqR == 1 && loc == wR) "Reversed fallback diverged"
      if gate == 0 then enforce (loc == f && loc == fR) "Unauthorized F verdict changed"
      a := addRow a loc w onN
      b := addRow b loc wR onR
      c := addRow c f w onN
      d := addRow d fR wR onR
      pilotF := pilotF + gate
      preview := preview + u
      previewInv := previewInv + uR
    | _ => throw <| IO.userError "Bad monitor columns"
  enforce (decide (a = ⟨8192,7494,434,256,8,3991,0,0,0,0,0⟩)) "Normal comparison changed"
  enforce (decide (b = ⟨8192,7502,690,0,0,1,0,0,0,0,0⟩)) "Reversed comparison changed"
  enforce (decide (c = ⟨8192,7748,419,2,23,3991,0,0,0,0,0⟩)) "Normal F comparison changed"
  enforce (decide (d = ⟨8192,6877,683,625,7,1,0,0,0,0,0⟩)) "Reversed F comparison changed"
  enforce (pilotF == 4362 && preview == 7863 && previewInv == 6713) "Preview tally mismatch"
  IO.println "Lean monitor OK. 8192 dual-polarity pairs. 3991 normal and 1 reversed admission."

def main (args : List String) : IO Unit := do
  match args with
  | ["monitor",path] => watchPanel path
  | [pairs,cert] => panel pairs; bins cert
  | [pairs] => panel pairs
  | _ => throw <| IO.userError "Expecting paired records and optional certification records"
