import {engine,room,T} from '../web/kit.js';
import {cabin} from '../web/duck.js';
import {fresh,output,albumFrames,albumPose,idAt} from './shared.js';
await fresh();
const poses=await albumFrames();
const R=engine(output);
const bird=cabin(room(R)),N=20,size=112,dim=N*size;
R.setSize(dim,dim,false);
R.shadowMap.enabled=false;
R.setScissorTest(true);
window.renderAlbum=(tile)=>{
    const cx=tile%5,cy=Math.floor(tile/5);
    for(let y=0;y<N;y++)for(let x=0;x<N;x++){
        let id=idAt((cy*N+y)*100+(cx*N+x));
        let f=poses.subarray(41*id,41*id+41);
        R.setViewport(x*size,(N-1-y)*size,size,size);
        R.setScissor(x*size,(N-1-y)*size,size,size);
        albumPose(bird,f);
        R.render(bird.scene,bird.cam)
    }
    if(R.getContext().isContextLost())throw Error('WebGL context lost');
    return output.toDataURL('image/jpeg',.978).split(',')[1]
};
window.renderer=R;
window.ready=true;
