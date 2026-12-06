"""Explicit mathematical operators for contextual model diagnostics.

No human category is inferred. Identifiers, source contexts and alternatives are
retained by the caller in the native episodic ledger. These computations do not
certify justice, consciousness, neurotype, cultural truth or model privacy.
References: Sagawa et al. 1911.08731; Nickel & Kiela 1705.08039; GUDHI.
"""
import math
from copy import deepcopy

def finite_number(value):
    try:valid=type(value) in (int,float) and math.isfinite(value)
    except OverflowError:valid=False
    if not valid:raise ValueError('FINITE_EXPLICIT_NUMBER_REQUIRED')
    return float(value)

def group_risks(losses,groups_original):
    """Empirical group means and worst-group risk with literal explicit labels.

    Groups must be defined and authorized outside this operator. Observed means
    do not extrapolate to missing populations or certify equitable generalization.
    """
    if not isinstance(losses,list) or not isinstance(groups_original,list) or not losses or len(losses)!=len(groups_original):raise ValueError('ALIGNED_NONEMPTY_LOSSES_AND_EXPLICIT_GROUPS_REQUIRED')
    values={};counts={}
    for loss,group in zip(losses,groups_original):
        if not isinstance(group,str) or not group:raise ValueError('LITERAL_GROUP_IDENTIFIER_REQUIRED_NOT_INFERRED')
        v=finite_number(loss)
        if v<0:raise ValueError('NONNEGATIVE_LOSS_REQUIRED')
        values.setdefault(group,[]).append(v);counts[group]=counts.get(group,0)+1
    risks={g:finite_number(math.fsum(v/counts[g] for v in values[g])) for g in values}
    return {'groups_original':deepcopy(groups_original),'losses_original':deepcopy(losses),'group_sample_counts':counts,'empirical_group_mean_losses':risks,
        'worst_observed_group_mean_loss':max(risks.values()),'justice_certified':False,'unobserved_groups_evaluated':False,'model_weights_changed':False}

def adversarial_group_update(weights,risks,*,eta):
    """Stable multiplicative DRO adversary update, not a model optimizer step."""
    if not isinstance(weights,dict) or not weights or set(weights)!=set(risks):raise ValueError('ALIGNED_EXPLICIT_GROUP_WEIGHT_AND_RISK_MAPS_REQUIRED')
    rate=finite_number(eta)
    if rate<0:raise ValueError('NONNEGATIVE_ADVERSARIAL_STEP_REQUIRED')
    logs={}
    for g,w in weights.items():
        w=finite_number(w);risk=finite_number(risks[g])
        if w<=0 or risk<0:raise ValueError('POSITIVE_WEIGHTS_AND_NONNEGATIVE_RISKS_REQUIRED')
        logs[g]=math.log(w)+rate*risk
        if not math.isfinite(logs[g]):raise ValueError('ADVERSARIAL_LOG_WEIGHT_OVERFLOW_REQUIRES_RESCALE')
    peak=max(logs.values());scaled={g:math.exp(v-peak) for g,v in logs.items()};total=math.fsum(scaled.values())
    return {'adversarial_group_weights':{g:v/total for g,v in scaled.items()},'groups_original':list(weights),'model_gradient_applied':False,'justice_certified':False}

def poincare_distance(u,v):
    """Curvature minus one distance on the open unit ball, preserving vectors.

    Choosing a geometry does not define human identities or validate an embedding.
    Formula uses asinh for stability near zero and rejects out-of-ball data.
    """
    if not isinstance(u,list) or not isinstance(v,list) or not u or len(u)!=len(v):raise ValueError('EQUAL_NONEMPTY_VECTOR_DIMENSIONS_REQUIRED')
    a=[finite_number(x) for x in u];b=[finite_number(x) for x in v]
    ua=math.fsum(x*x for x in a);vb=math.fsum(x*x for x in b)
    if not math.isfinite(ua) or not math.isfinite(vb) or ua>=1 or vb>=1:raise ValueError('OPEN_UNIT_BALL_REQUIRED_NO_SILENT_PROJECTION')
    delta=math.sqrt(math.fsum((x-y)**2 for x,y in zip(a,b)))
    return 2*math.asinh(delta/(math.sqrt(1-ua)*math.sqrt(1-vb)))

def h0_persistence(distance_matrix,labels_original):
    """Exact H0 barcode of a finite symmetric dissimilarity filtration.

    Kruskal unions give component mergers for the threshold graph and its Rips
    clique complex. No triangle inequality or semantic metric is inferred.
    Does not compute higher homology or infer validity of a person's thought.
    """
    if not isinstance(labels_original,list):raise ValueError('EXPLICIT_LITERAL_NODE_LABEL_LIST_REQUIRED')
    n=len(labels_original)
    if not isinstance(distance_matrix,list) or not n or len(distance_matrix)!=n or n>400:raise ValueError('EXPLICIT_FINITE_DISTANCE_MATRIX_WITHIN_BUDGET_REQUIRED')
    if len(set(labels_original))!=n or not all(isinstance(x,str) for x in labels_original):raise ValueError('UNIQUE_LITERAL_NODE_LABELS_REQUIRED')
    d=[]
    for row in distance_matrix:
        if not isinstance(row,list) or len(row)!=n:raise ValueError('SQUARE_DISTANCE_MATRIX_REQUIRED')
        d.append([finite_number(x) for x in row])
    for i in range(n):
        if d[i][i]!=0:raise ValueError('ZERO_DIAGONAL_REQUIRED')
        for j in range(n):
            if d[i][j]<0 or d[i][j]!=d[j][i]:raise ValueError('NONNEGATIVE_SYMMETRIC_DISSIMILARITY_REQUIRED')
    parent=list(range(n))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    bars=[];mergers=[]
    for distance,i,j in sorted((d[i][j],i,j) for i in range(n) for j in range(i+1,n)):
        a,b=find(i),find(j)
        if a==b:continue
        parent[b]=a;bars.append({'birth':0.,'death':distance});mergers.append({'scale':distance,'edge_original':[labels_original[i],labels_original[j]]})
    bars.append({'birth':0.,'death':None,'unbounded_component':True})
    return {'labels_original':deepcopy(labels_original),'distance_matrix_original':deepcopy(distance_matrix),'H0_bars':bars,'mergers':mergers,
        'higher_homology_computed':False,'semantic_interpretation_certified':False,'human_diagnosis_inferred':False}

def graph_cycle_rank(nodes_original,edges_original):
    """First Betti number of a simple undirected graph, not of a filled Rips complex."""
    if not isinstance(nodes_original,list) or not isinstance(edges_original,list) or not all(isinstance(x,str) for x in nodes_original) or len(set(nodes_original))!=len(nodes_original):raise ValueError('UNIQUE_LITERAL_GRAPH_NODES_REQUIRED')
    parent={x:x for x in nodes_original};edges=set()
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for edge in edges_original:
        if not isinstance(edge,list) or len(edge)!=2 or not all(isinstance(x,str) and x in parent for x in edge) or edge[0]==edge[1]:raise ValueError('EXPLICIT_SIMPLE_GRAPH_EDGES_REQUIRED')
        edges.add(tuple(sorted(edge)))
    for u,v in edges:parent[find(v)]=find(u)
    components=len({find(n) for n in nodes_original})
    return {'nodes_original':deepcopy(nodes_original),'edges_original':deepcopy(edges_original),'components':components,'simple_graph_edges':len(edges),
        'graph_first_betti_number':len(edges)-len(parent)+components,'filled_rips_homology_computed':False,'human_or_cultural_interpretation_inferred':False}
