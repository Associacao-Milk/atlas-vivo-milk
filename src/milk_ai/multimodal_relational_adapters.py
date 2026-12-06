"""Opt-in trainable relational signal adapters, without replacing MILK engines.

Complete originals and masks remain alongside derived features. No diagnosis,
identity inference, arbitrary source execution, destructive weight zeroization,
cryptographic enclave claim, H-infinity claim or subjective consciousness claim.
PyTorch is optional until this module is explicitly imported by trusted code.
"""
from copy import deepcopy
import hashlib,json,math
import torch
from torch import nn
from torch.nn import functional as F

def checked_tensor(value,ndim):
    if not isinstance(value,torch.Tensor) or value.ndim!=ndim or value.dtype not in (torch.float32,torch.float64) or not torch.isfinite(value).all():raise ValueError('FINITE_FLOAT32_OR_FLOAT64_TENSOR_WITH_EXPLICIT_RANK_REQUIRED')
    if any(d==0 for d in value.shape):raise ValueError('NONEMPTY_TENSOR_REQUIRED')
    return value

def tensor_sha(value):
    """Bind adapter review to explicit tensor bytes and metadata, not its label."""
    raw=value.detach().cpu().contiguous().numpy().tobytes()
    return hashlib.sha256(str((tuple(value.shape),str(value.dtype))).encode()+raw).hexdigest()

def lossless_utf8_signals(texts,*,device=None,dtype=torch.float32):
    """Variable-length original bytes, right padding and explicit validity mask.

    A byte signal is not an acoustic waveform, token embedding or translation.
    No max_len truncation; original strings, bytes and lengths remain recoverable.
    Empty text and a valid zero signal remain distinct from padded positions.
    """
    if not isinstance(texts,list) or not texts or not all(isinstance(x,str) for x in texts):raise ValueError('NONEMPTY_EXPLICIT_TEXT_LIST_REQUIRED')
    if dtype not in (torch.float32,torch.float64):raise ValueError('EXPLICIT_SUPPORTED_SIGNAL_DTYPE_REQUIRED')
    encoded=[x.encode('utf8') for x in texts];length=max(1,max(map(len,encoded)))
    signal=torch.zeros(len(texts),1,length,device=device,dtype=dtype);mask=torch.zeros(len(texts),length,device=device,dtype=torch.bool)
    for i,b in enumerate(encoded):
        if b:signal[i,0,:len(b)]=torch.tensor(list(b),device=device,dtype=dtype)/255.;mask[i,:len(b)]=True
    return {'signal':signal,'valid_mask':mask,'texts_original':list(texts),'bytes_original':encoded,'lengths_original':[len(b) for b in encoded],'truncated':False,'acoustic_or_semantic_interpretation_inferred':False}

class MorletSignalFeatures(nn.Module):
    """Trainable sampled Morlet bank alongside the original signal and mask.

    Analytic zero-frequency correction and finite sampled kernels; no claim of
    lossless inversion, continuous-time exactness or recognizing cultural meaning.
    """
    def __init__(self,*,scales=8,kernel_size=33,features=16):
        super().__init__()
        if type(scales) is not int or type(features) is not int or type(kernel_size) is not int or scales<1 or features<1 or kernel_size<3 or kernel_size%2!=1:raise ValueError('POSITIVE_DIMENSIONS_AND_ODD_KERNEL_REQUIRED')
        self.scales=scales;self.kernel_size=kernel_size;self.features=features
        self.log_scale=nn.Parameter(torch.linspace(0.,2.,scales));self.frequency=nn.Parameter(torch.full((scales,),5.))
        self.projection=nn.Conv1d(scales*2,features,kernel_size=1)
    def forward(self,signal,valid_mask):
        checked_tensor(signal,3)
        if signal.shape[1]!=1 or valid_mask.dtype!=torch.bool or valid_mask.shape!=(signal.shape[0],signal.shape[2]) or valid_mask.device!=signal.device:raise ValueError('ALIGNED_EXPLICIT_SIGNAL_MASK_REQUIRED')
        if self.log_scale.device!=signal.device or self.log_scale.dtype!=signal.dtype:raise ValueError('ADAPTER_DEVICE_AND_DTYPE_MUST_MATCH_SIGNAL')
        t=torch.arange(-(self.kernel_size//2),self.kernel_size//2+1,device=signal.device,dtype=signal.dtype)
        a=F.softplus(self.log_scale)[:,None]+1e-4;w=self.frequency[:,None];u=t[None,:]/a
        envelope=math.pi**(-.25)*torch.exp(-u.square()/2)/torch.sqrt(a)
        real=envelope*(torch.cos(w*u)-torch.exp(-w.square()/2));imag=envelope*torch.sin(w*u)
        masked=signal*valid_mask[:,None,:]
        re=F.conv1d(masked,real[:,None,:],padding=self.kernel_size//2);im=F.conv1d(masked,imag[:,None,:],padding=self.kernel_size//2)
        features=self.projection(torch.cat([re,im],dim=1)).transpose(1,2)*valid_mask[:,:,None]
        if not torch.isfinite(features).all():raise ValueError('NONFINITE_DERIVED_SIGNAL_FEATURES')
        return {'signal_original':signal.clone(),'valid_mask_original':valid_mask.clone(),'sampled_wavelet_real':re,'sampled_wavelet_imag':im,'features':features,'silence_meaning_inferred':False}

class ContextualPositiveMetric(nn.Module):
    """Context-conditioned positive metric; not a learned Levi-Civita connection.

    Context vectors must be explicitly supplied, not human categories inferred
    from sound or appearance. Quadratic form is not a global geodesic solver.
    """
    def __init__(self,dimensions,context_dimensions,*,epsilon=1e-4):
        super().__init__()
        if type(dimensions) is not int or type(context_dimensions) is not int or dimensions<1 or context_dimensions<1 or not 0<float(epsilon)<1:raise ValueError('POSITIVE_METRIC_DIMENSIONS_AND_REGULARIZER_REQUIRED')
        self.dimensions=dimensions;self.context_dimensions=context_dimensions;self.epsilon=float(epsilon)
        self.generator=nn.Linear(context_dimensions,dimensions*dimensions)
    def metric(self,context):
        checked_tensor(context,2)
        if context.shape[1]!=self.context_dimensions:raise ValueError('CONTEXT_DIMENSION_MISMATCH')
        a=self.generator(context).reshape(-1,self.dimensions,self.dimensions);lower=torch.tril(a,-1)
        lower=lower+torch.diag_embed(F.softplus(torch.diagonal(a,dim1=-2,dim2=-1))+self.epsilon)
        g=lower@lower.transpose(-1,-2)+self.epsilon*torch.eye(self.dimensions,device=context.device,dtype=context.dtype)
        if not torch.isfinite(g).all():raise ValueError('METRIC_OVERFLOW_REQUIRES_RESCALE')
        return g
    def squared_local_distance(self,u,v,context):
        checked_tensor(u,2);checked_tensor(v,2)
        if u.shape!=v.shape or u.shape!=(context.shape[0],self.dimensions):raise ValueError('ALIGNED_LOCAL_VECTOR_AND_CONTEXT_BATCH_REQUIRED')
        difference=u-v;g=self.metric(context)
        return torch.einsum('bi,bij,bj->b',difference,g,difference).clamp_min(0)

class DelayCoordinates(nn.Module):
    """Past-only delayed coordinates and masks; no fabricated boundary samples.

    Does not assert Takens hypotheses hold for language or reconstruct intention.
    """
    def __init__(self,*,branches=4,delay=3):
        super().__init__()
        if type(branches) is not int or type(delay) is not int or branches<1 or delay<1:raise ValueError('POSITIVE_INTEGER_DELAY_CONFIGURATION_REQUIRED')
        self.branches=branches;self.delay=delay
    def forward(self,x,valid_mask):
        checked_tensor(x,3);b,t,d=x.shape
        if valid_mask.dtype!=torch.bool or valid_mask.shape!=(b,t) or valid_mask.device!=x.device:raise ValueError('ALIGNED_DELAY_MASK_REQUIRED')
        values=[];masks=[]
        for k in range(self.branches):
            shift=k*self.delay;y=torch.zeros_like(x);mask=torch.zeros_like(valid_mask)
            if shift<t:y[:,shift:]=x[:,:t-shift];mask[:,shift:]=valid_mask[:,:t-shift]
            values.append(y*mask[:,:,None]);masks.append(mask)
        return {'input_original':x.clone(),'valid_mask_original':valid_mask.clone(),'delay_coordinates':torch.stack(values,dim=2),'delay_valid_mask':torch.stack(masks,dim=2),'human_intention_inferred':False}

class OfflineFourierFeatures(nn.Module):
    """Noncausal spectral operator for explicit complete offline observations.

    Never a drop-in replacement for causal language attention. Original features
    are retained and no cognitive diagnosis is generated from spectral statistics.
    """
    def __init__(self,dimensions,*,modes=16):
        super().__init__()
        if type(dimensions) is not int or type(modes) is not int or dimensions<1 or modes<1:raise ValueError('POSITIVE_SPECTRAL_DIMENSIONS_REQUIRED')
        self.dimensions=dimensions;self.modes=modes
        self.real=nn.Parameter(torch.randn(dimensions,dimensions,modes)*.01);self.imag=nn.Parameter(torch.randn(dimensions,dimensions,modes)*.01)
    def forward(self,x,*,context_mode):
        checked_tensor(x,3)
        if context_mode!='OFFLINE_FULL_CONTEXT':raise ValueError('NONCAUSAL_SPECTRAL_OPERATOR_REQUIRES_EXPLICIT_OFFLINE_SCOPE')
        if x.shape[2]!=self.dimensions:raise ValueError('SPECTRAL_FEATURE_DIMENSION_MISMATCH')
        z=torch.fft.rfft(x.transpose(1,2),dim=-1,norm='ortho');n=min(self.modes,z.shape[-1]);out=torch.zeros_like(z)
        w=torch.complex(self.real[:,:,:n],self.imag[:,:,:n]);out[:,:,:n]=torch.einsum('bim,iom->bom',z[:,:,:n],w)
        features=torch.fft.irfft(out,n=x.shape[1],dim=-1,norm='ortho').transpose(1,2)
        return {'input_original':x.clone(),'spectral_features':features,'modes_exercised':n,'causal_language_attention_replaced':False,'neurotype_inferred':False}

def predictive_disagreement(logits_samples):
    """Ensemble entropy decomposition; no inference of sacredness or human intent."""
    checked_tensor(logits_samples,3)
    if logits_samples.shape[0]<2 or logits_samples.shape[2]<2:raise ValueError('MULTIPLE_PREDICTIVE_SAMPLES_AND_CLASSES_REQUIRED')
    logp=F.log_softmax(logits_samples,dim=-1);p=logp.exp();mean=p.mean(dim=0)
    entropy_mean=-(mean*mean.clamp_min(torch.finfo(mean.dtype).tiny).log()).sum(dim=-1)
    entropy_expected=-(p*logp).sum(dim=-1).mean(dim=0)
    return {'predictive_entropy':entropy_mean,'expected_entropy':entropy_expected,'mutual_information_estimate':(entropy_mean-entropy_expected).clamp_min(0),'generation_automatically_disabled':False,'silence_or_cultural_meaning_inferred':False}

def robust_group_objective(logits,targets,groups,*,group_weights):
    """Differentiable group-risk objective; absent groups remain unassessed.

    Not a transfer-function H-infinity norm or a universal fairness certificate.
    No protected human category is inferred; explicit identifiers are required.
    """
    checked_tensor(logits,2)
    if targets.dtype!=torch.long or targets.shape!=(logits.shape[0],) or not isinstance(groups,list) or len(groups)!=logits.shape[0] or not all(isinstance(g,str) for g in groups):raise ValueError('ALIGNED_EXPLICIT_TARGETS_AND_GROUP_IDENTIFIERS_REQUIRED')
    if not isinstance(group_weights,dict) or not group_weights or not set(groups)<=set(group_weights):raise ValueError('EXPLICIT_POSITIVE_GROUP_WEIGHT_MAP_REQUIRED')
    if any(type(w) not in (int,float) or not math.isfinite(w) or w<=0 for w in group_weights.values()):raise ValueError('FINITE_POSITIVE_GROUP_WEIGHTS_REQUIRED')
    losses=F.cross_entropy(logits,targets,reduction='none');risk={}
    for g in dict.fromkeys(groups):
        indices=torch.tensor([i for i,x in enumerate(groups) if x==g],device=logits.device);risk[g]=losses[indices].mean()
    total=sum(group_weights[g] for g in risk)
    objective=sum((group_weights[g]/total)*value for g,value in risk.items())
    return {'objective':objective,'individual_losses':losses,'observed_group_risks':risk,'worst_observed_group_risk':torch.stack(list(risk.values())).max(),'groups_original':list(groups),'absent_groups_unassessed':[g for g in group_weights if g not in risk],'H_infinity_certified':False,'justice_certified':False}

class ScopedLowRankAdapter(nn.Module):
    """Opt-in adapter with frozen copied base and caller-authorized use.

    This is not an encrypted hardware enclave or Shamir implementation. Revoking
    use never zeros shared model weights, optimizers, checkpoints or originals.
    Actual authentication and quorums belong to the trusted native authorization.
    """
    def __init__(self,base_weight,*,rank,native_authorizer,scope_original):
        super().__init__();checked_tensor(base_weight,2)
        if type(rank) is not int or not 1<=rank<=min(base_weight.shape) or not callable(native_authorizer):raise ValueError('SCOPED_RANK_AND_TRUSTED_NATIVE_AUTHORIZATION_REQUIRED')
        self.register_buffer('base_weight',base_weight.detach().clone());self.scope_original=deepcopy(scope_original);self.native_authorizer=native_authorizer;self.use_withdrawn=False
        out,inn=base_weight.shape
        self.A=nn.Parameter(torch.randn(rank,inn,device=base_weight.device,dtype=base_weight.dtype)*.01);self.B=nn.Parameter(torch.zeros(out,rank,device=base_weight.device,dtype=base_weight.dtype))
    def withdraw_use(self,*,decision_original):
        self.use_withdrawn=True;return {'decision_original':deepcopy(decision_original),'use_withdrawn':True,'weights_destroyed':False,'weights_forgotten_claimed':False}
    def forward(self,x,*,purpose_original):
        checked_tensor(x,3)
        if x.shape[2]!=self.base_weight.shape[1]:raise ValueError('ADAPTER_INPUT_DIMENSION_MISMATCH')
        base=F.linear(x,self.base_weight)
        request={'scope_original':deepcopy(self.scope_original),'purpose_original':deepcopy(purpose_original),'operation':'USE_EXPERIMENTAL_SCOPED_ADAPTER',
            'base_sha256':tensor_sha(self.base_weight),'adapter_A_sha256':tensor_sha(self.A),'adapter_B_sha256':tensor_sha(self.B)}
        h=hashlib.sha256(json.dumps(request,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()
        reply=None if self.use_withdrawn else self.native_authorizer(deepcopy(request))
        allowed=isinstance(reply,dict) and reply.get('allow_use') is True and reply.get('request_sha256')==h
        if allowed and (request['base_sha256']!=tensor_sha(self.base_weight) or request['adapter_A_sha256']!=tensor_sha(self.A) or request['adapter_B_sha256']!=tensor_sha(self.B)):raise ValueError('ADAPTER_CHANGED_DURING_NATIVE_REVIEW')
        return {'base_output':base,'output':base+F.linear(F.linear(x,self.A),self.B) if allowed else base,'adapter_used':allowed,'input_original':x.clone(),'weights_zeroized':False,'TEE_or_crypto_certified':False}

def register_signal_executor(creative_session):
    """Register a real local signal workflow on the existing native creative session.

    Authorization, source controls and result evaluation stay with that session.
    Explicit numeric signals, masks and seed are preserved. This experimental
    feature pipeline neither decodes speech nor replaces the language model.
    """
    from pathlib import Path
    from .creative_engineering import RegisteredExecutor
    definitions={'RelationalSignalFeatures':{'input':{'required':{
        'signal_json':('STRING',),'mask_json':('STRING',),'features':('INT',{'min':1,'max':64}),
        'scales':('INT',{'min':1,'max':32}),'kernel_size':('INT',{'min':3,'max':129}),
        'seed':('INT',{'min':0,'max':2147483647})}},'output':['RELATIONAL_FEATURE_RECORD']}}
    def native_execute(workflow,request):
        if len(workflow)!=1:raise ValueError('EXPLICIT_SINGLE_SIGNAL_NODE_REQUIRED_OTHER_NODES_RETAINED_BY_PLAN')
        node=next(iter(workflow.values()))
        if node.get('class_type')!='RelationalSignalFeatures':raise ValueError('REGISTERED_SIGNAL_NODE_REQUIRED')
        cfg=node['inputs']
        if len(cfg['signal_json'])+len(cfg['mask_json'])>2_000_000:raise ValueError('SIGNAL_PAYLOAD_REQUIRES_NATIVE_BUDGET_REVIEW')
        signal_values=json.loads(cfg['signal_json']);mask_values=json.loads(cfg['mask_json'])
        # JSON Boolean masks must be explicit; converting arbitrary numbers to
        # true would erase the distinction between observed and padded positions.
        if not isinstance(mask_values,list) or not all(isinstance(row,list) and all(type(x) is bool for x in row) for row in mask_values):raise ValueError('EXPLICIT_BOOLEAN_SIGNAL_MASK_REQUIRED')
        signal=torch.tensor(signal_values,dtype=torch.float32);mask=torch.tensor(mask_values,dtype=torch.bool)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(cfg['seed']);adapter=MorletSignalFeatures(scales=cfg['scales'],kernel_size=cfg['kernel_size'],features=cfg['features'])
            with torch.no_grad():result=adapter(signal,mask)
        return {'scope':'LOCAL_SAMPLED_SIGNAL_FEATURE_PIPELINE_NOT_LANGUAGE_OR_CONSCIOUSNESS_CERTIFICATION',
            'request_original':deepcopy(request),'signal_original':signal_values,'valid_mask_original':mask_values,
            'derived_features':result['features'].tolist(),'configuration_original':deepcopy(cfg),
            'weights_changed':False,'silence_meaning_inferred':False,'external_service_called':False}
    source_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    entry=RegisteredExecutor('milk.relational_signal_features.v1',source_hash,native_execute,definitions,'PT_DECLARED_LOCAL_PROCESSING',False,'signal-features.v1')
    creative_session.register_executor(entry)
    return {'registered_executor':entry.name,'implementation_sha256':source_hash,'previous_executors_replaced':False,'observed_definitions':definitions}
