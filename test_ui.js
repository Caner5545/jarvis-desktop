const fs=require('fs'),vm=require('vm'),assert=require('assert');
const s=fs.readFileSync(__dirname+'/ui.html','utf8').split('<script>')[1].split('</script>')[0];
const code=s.slice(s.indexOf('let speechEpoch=0,'),s.indexOf('function demo(q)'));
const elems={barge:{checked:true},heard:{},voice:{},testing:{checked:false},wake:{}};
let stop=false,awaiting;
const ctx={
 $:x=>elems[x]??{},post:async(path)=>({stop,text:stop?'Jarvis stopp':'anderer Satz'}),
 Blob, URL:{revokeObjectURL(){},createObjectURL(){return 'blob:test'}},console,
 state(){},arm(w){w.armed=true},resumeRound(){},disableWake(){ctx.wake=null},
 enabled:true,cloud:true,rec:null,talk:true,tur:false,
 Audio:function(){this.src='blob:test';this.pause=()=>{this.paused=true};this.play=async()=>{this.paused=false};this.paused=false},
 wake:{temporary:false},player:null
};
vm.createContext(ctx);vm.runInContext(code,ctx);
(async()=>{
 ctx.player=new ctx.Audio();let w=ctx.wake,a=ctx.player;stop=true;
 await ctx.checkBarge(w,[],a);
 assert.equal(ctx.player,null);assert(w.armed);
 ctx.wake={temporary:false};w=ctx.wake;ctx.player=new ctx.Audio();a=ctx.player;stop=false;
 await ctx.checkBarge(w,[],a);assert.equal(ctx.player,a);assert(!a.paused);
 ctx.wake={temporary:true};w=ctx.wake;ctx.player=new ctx.Audio();a=ctx.player;stop=true;
 await ctx.checkBarge(w,[],a);assert(!ctx.wake);assert(!ctx.player);
 // Mikrofonpegel allein darf die Ausgabe nie pausieren.
 const callback=s.slice(s.indexOf('if(player && !player.blockInterrupt'),s.indexOf('stopAudio=null;stopBlocks=[];'))
 assert(callback.includes('stopCount>=3&&stopQuiet>=6'))
 assert(!callback.includes('.pause('))
 ctx.wake={temporary:false};w=ctx.wake;stop=true;
 await ctx.playVoice('say',{text:'Sag Jarvis, Stopp!'});a=ctx.player
 assert(a.blockInterrupt);await ctx.checkBarge(w,[],a);assert.equal(ctx.player,a)
 await ctx.playVoice('say',{text:'Das Wetter heute'});const newer=ctx.player
 assert(!newer.blockInterrupt);await ctx.checkBarge(w,[],a);assert.equal(ctx.player,newer)
 ctx.silence();assert(w.skip>Date.now())
 // Cancellation while server is still synthesizing.
 ctx.wake={temporary:false};ctx.post=()=>new Promise(r=>awaiting=r);
 let task=ctx.playVoice('say',{});ctx.silence();awaiting(new Blob());await task;assert(!ctx.player);
 console.log('8 Tests zur Audiowiedergabe bestanden');
})().catch(e=>{console.error(e);process.exitCode=1});
