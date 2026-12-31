// Hinge follows the current lower pin. Match research/sweep.hpp, then stay
// closed as the MuJoCo body loads the two vertical rail slides.
export function opening(f){
 const r=Math.hypot(f[7],f[8]),k=r<1e-10?1:Math.sin(r)/r
 const gap=f[3]+29*(Math.cos(r)-1)-6.3*Math.abs(k*f[8])
 const q=Math.max(0,Math.min(1,(gap-.04)/4.96))
 return q*q*(3-2*q)
}
