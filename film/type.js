export const snow='#f7f7f1',warm='#ffbd38',ice='#68f1d3',bad='#ff694f',ink='#07111a';
export const fmt=(v,digits=0)=>Number(v).toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
export function typeset(c,w=1080,h=1350){
    function rect(x,y,w,h,col,alpha=1){
        c.save();c.globalAlpha*=alpha;c.fillStyle=col;c.fillRect(x,y,w,h);c.restore()
    }
    function line(x,y,X,Y,col,width=2,a=1){
        c.save();c.globalAlpha*=a;c.strokeStyle=col;c.lineWidth=width;
        c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke();c.restore()
    }
    function circ(x,y,r,col,width=0,a=1){
        c.save();c.globalAlpha*=a;c.strokeStyle=c.fillStyle=col;c.lineWidth=width;
        c.beginPath();c.arc(x,y,r,0,2*Math.PI);width?c.stroke():c.fill();c.restore()
    }
    function gradient(start,end,alpha=.95,l=0,W=w){
        let g=c.createLinearGradient(0,start,0,end);
        for(let [t,a] of [[0,0],[.23,.16],[.53,.62],[1,.99]])g.addColorStop(t,'rgba(3,8,15,'+a*alpha+')');
        rect(l,Math.min(start,end),W,Math.abs(start-end),g)
    }
    function letter(txt,x,y,size=30,color=snow,align='left',font='Plex',weight=600,spacing=0,max=9999,shadow=true){
        c.save();
        c.font=weight+' '+size+'px '+font;
        c.letterSpacing=spacing+'px';
        c.textAlign=align;c.textBaseline='alphabetic';
        c.fillStyle=color;
        if(shadow){
            c.shadowColor='rgba(0,0,0,.34)';
            c.shadowBlur=w<=1080?7:4;c.shadowOffsetY=1.2;
        }
        c.fillText(txt,x,y,max);
        let width=c.measureText(txt).width;c.restore();return width
    }
    function mono(txt,x,y,size=26,color=snow,align='left',space=1.2,max=w-110){
        return letter(txt,x,y,size,color,align,'Plex',600,space,max)
    }
    function title(txt,x,y,size=100,color=snow,align='left',max=w-108){
        return letter(txt,x,y,size,color,align,'Cond',900,-.016*size,max)
    }
    function label(txt,x,y,size=50,color=snow,align='left',max=w-108){
        return letter(txt,x,y,size,color,align,'Barlow',700,-.022*size,max)
    }
    function mark(x,y,size,col=snow){
        c.save();c.translate(x,y);c.scale(size/100,size/100);c.fillStyle=col;
        c.beginPath();c.moveTo(-44,28);c.lineTo(-1,-41);c.lineTo(29,27);c.lineTo(-1,6);c.fill();
        c.lineWidth=5;c.strokeStyle=warm;c.beginPath();c.ellipse(-4,3,54,11,-.47,-.94,4.5);c.stroke();
        c.restore()
    }
    function slate(left,right='SIMULATION',color=warm){
        gradient(254,0,.68);circ(65,74,9,color);
        mono(left,91,84,28,snow,'left',1,600);
        mono(right,w-55,84,26,snow,'right',2,330);
    }
    function bottom(a,b,col=warm,y=1231,s=134){
        gradient(y-411,h,.96);
        title(a,53,y-s*.91,s*.79,snow);
        title(b,51,y,s,col);
    }
    function tag(text,x,y,col=warm,sz=28){
        c.save();c.font='600 '+sz+'px Plex';c.letterSpacing='1px';let n=c.measureText(text).width;
        rect(x,y-sz*1.08,n+30,1.5*sz,col);letter(text,x+15,y,sz,ink,'left','Plex',600,1,999,false);c.restore();return n+30
    }
    function bracket(x,y,size,inner=0,col=snow){
        let l=inner||size*.21;
        for(let s of [-1,1])for(let k of [-1,1]){
            let u=x+size*s,v=y+size*k;
            line(u,v,u-l*s,v,col,3,.85);line(u,v,u,v-l*k,col,3,.85)
        }
    }
    return {rect,line,circ,gradient,letter,mono,title,label,mark,slate,bottom,tag,bracket}
}
