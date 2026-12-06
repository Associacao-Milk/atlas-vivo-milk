/* MILK-owned visual competence. Client hosting does not transfer architecture.
 * Inject pinned local Three.js and trusted native authorizer/receipt verifier.
 * This controller neither acquires sensors nor generates speech/model weights.
 */
export class Milk3DPresence {
  constructor({THREE, model, clips, sourceReceipt, authorize, verifyActionReceipt, storeEpisode}) {
    if (!THREE?.AnimationMixer || !model?.isObject3D || !Array.isArray(clips) ||
        typeof authorize !== 'function' || typeof verifyActionReceipt !== 'function' || typeof storeEpisode !== 'function') throw Error('TRUSTED_NATIVE_DEPENDENCIES_REQUIRED');
    if (sourceReceipt?.verified !== true || !/^[a-f0-9]{64}$/.test(sourceReceipt.sha256 ?? '') || !sourceReceipt.source_id) throw Error('VERIFIED_SOURCE_RECEIPT_REQUIRED');
    let meshes=0; model.traverse(node=>{if(node.isMesh)meshes++;});
    if(!meshes)throw Error('REAL_MESH_REQUIRED_EMPTY_SCENE_IS_NOT_SCULPTURE');
    this.clips=new Map();
    for(const clip of clips){
      if(!clip?.name || this.clips.has(clip.name) || !Number.isFinite(clip.duration) || clip.duration<=0 || !clip.tracks?.length)throw Error('UNIQUE_NONEMPTY_ANIMATION_CLIPS_REQUIRED');
      for(const track of clip.tracks)if(!track.times?.length || !track.values?.length || !Array.from(track.times).every(Number.isFinite) || !Array.from(track.values).every(Number.isFinite))throw Error('FINITE_ANIMATION_TRACKS_REQUIRED');
      this.clips.set(clip.name,clip);
    }
    this.model=model;this.mixer=new THREE.AnimationMixer(model);this.authorize=authorize;
    this.verifyActionReceipt=verifyActionReceipt;this.storeEpisode=storeEpisode;
    this.source=structuredClone(sourceReceipt);this.state='IDLE';this.motionReduced=false;
    this.actions=[];this.activeAction=null;this.sourceMeshes=meshes;this.sequence=0;this._queue=Promise.resolve();
  }
  snapshot(){return {architecture_owner:'MILK',source_original:structuredClone(this.source),state:this.state,
    mesh_count_observed:this.sourceMeshes,animation_clip_names:[...this.clips.keys()],reduced_motion:this.motionReduced,
    action_receipts_original:structuredClone(this.actions),sequence:this.sequence,
    human_identity_inferred:false,subjective_consciousness_claimed:false,implicit_capture:false};}
  handle(event){
    const original=structuredClone(event);
    const task=this._queue.then(()=>this._handle(original));
    this._queue=task.catch(()=>{});return task;
  }
  async _handle(event){
    const original=structuredClone(event);
    if(!event || !['PLAY_CLIP','SILENCE_EXPRESSION','PAUSE','RESUME','REDUCED_MOTION','ACTION_RECEIPT'].includes(event.type))throw Error('UNKNOWN_EVENT_RETAIN_AT_NATIVE_CALLER_FOR_REVIEW');
    if(event.type==='PLAY_CLIP' && !this.clips.has(event.clip))throw Error('CLIP_NOT_AVAILABLE_NO_FABRICATED_CAPABILITY');
    if(event.type==='REDUCED_MOTION' && typeof event.enabled!=='boolean')throw Error('EXPLICIT_PRESENTATION_PREFERENCE_REQUIRED');
    const request={operation:'LOCAL_3D_PRESENCE_EVENT',event_original:original,source_sha256:this.source.sha256,sequence:this.sequence,architecture_owner:'MILK'};
    const answer=await this.authorize(structuredClone(request));
    // The trusted host binds the exact request, not a boolean from model output.
    if(answer?.allow!==true || JSON.stringify(answer.bound_request)!==JSON.stringify(request))return {state:'NOT_EXECUTED',event_original:original,prior: this.snapshot()};
    if(event.type==='ACTION_RECEIPT'){
      if(!/^[a-f0-9]{64}$/.test(event.receipt?.sha256??''))return {state:'UNVERIFIED_ACTION_NOT_DISPLAYED_AS_EXECUTED',event_original:original,prior:this.snapshot()};
      const verified=await this.verifyActionReceipt(structuredClone(event.receipt));
      if(verified?.verified!==true || verified.receipt_sha256!==event.receipt?.sha256)return {state:'UNVERIFIED_ACTION_NOT_DISPLAYED_AS_EXECUTED',event_original:original,prior:this.snapshot()};
    }
    await this.storeEpisode({phase:'AUTHORIZED_EVENT_BEFORE_VISUAL_SIDE_EFFECT',request_original:request});
    try {
      if(event.type==='PLAY_CLIP'){
        this.mixer.stopAllAction();this.activeAction=this.mixer.clipAction(this.clips.get(event.clip));this.activeAction.reset().play();
        this.mixer.timeScale=this.motionReduced?0:1;this.state=this.motionReduced?'REDUCED_MOTION':'ANIMATING';
      } else if(event.type==='SILENCE_EXPRESSION') {this.mixer.timeScale=0;this.state='SILENCE_EXPRESSION';}
      else if(event.type==='PAUSE') {this.mixer.timeScale=0;this.state='PAUSED';}
      else if(event.type==='RESUME') {this.mixer.timeScale=this.motionReduced?0:1;this.state=this.motionReduced?'REDUCED_MOTION':(this.activeAction?'ANIMATING':'IDLE');}
      else if(event.type==='REDUCED_MOTION') {this.motionReduced=event.enabled;this.mixer.timeScale=event.enabled?0:1;this.state=event.enabled?'REDUCED_MOTION':(this.activeAction?'ANIMATING':'IDLE');}
      else if(event.type==='ACTION_RECEIPT') {this.actions.push(structuredClone(event.receipt));}
      this.sequence++;
      const result={state:'VISUAL_EVENT_EXECUTED',event_original:original,snapshot:this.snapshot()};
      await this.storeEpisode({phase:'VISUAL_EVENT_AFTER',result_original:result});return result;
    } catch(error){
      this.mixer.timeScale=0;this.state='VISUAL_EXECUTION_FAILED_REQUIRES_REVIEW';
      // Original event and receipt stay with the trusted durable host. No claim
      // of rollback or exactly-once execution after a storage failure.
      throw error;
    }
  }
  tick(deltaSeconds){
    if(typeof deltaSeconds!=='number'||!Number.isFinite(deltaSeconds)||deltaSeconds<0||deltaSeconds>1)throw Error('BOUNDED_FRAME_INTERVAL_REQUIRED_NO_SILENT_TIME_CLAMP');
    this.mixer.update(deltaSeconds);this.model.updateMatrixWorld(true);
    this.model.traverse(node=>{if(node.isSkinnedMesh)node.skeleton.update();});
    return this.snapshot();
  }
}
