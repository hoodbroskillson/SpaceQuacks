// Inputs to a step take effect at its beginning. A recorded row is the state
// at the end of that step, so a change in row i happens at tick i - 1.
export function annotate(flight){
    const rows=flight.frames;
    const events=flight.events??=[];
    for(let i=flight.scanned||1;i<rows.length;i++){
        let row=rows[i];
        if(row[40]!==rows[i-1][40])events.push({tick:i-1,map:row[40]});
        let e=events.at(-1);
        if(e&&e.correct==null&&row[20]===e.map)e.correct=i;
    }
    flight.scanned=rows.length;
    return events
}
export function eventAt(flight,t){
    let k=flight.events.length-1;
    while(k>=0&&flight.events[k].tick+1>t*50+.00001)k--;
    return k>=0?flight.events[k]:null
}
export function changeAt(flight,t){
    const tick=Math.max(0,Math.min(flight.frames.length-2,Math.floor(t*50+.00001)));
    const code=((flight.frames[tick][40]+2)%4)||4;
    const earlier=flight.events.filter(e=>e.tick<tick).map(e=>e.tick+'.'+(e.map||4));
    earlier.push(tick+'.'+code);
    return earlier.join(',')
}
export function markers(flight,duration,container){
    container.replaceChildren();
    let frag=document.createDocumentFragment();
    for(const e of flight.events){
        let m=document.createElement('i');
        m.style.left=(100*e.tick/(duration*50))+'%';frag.appendChild(m)
    }
    container.appendChild(frag)
}
