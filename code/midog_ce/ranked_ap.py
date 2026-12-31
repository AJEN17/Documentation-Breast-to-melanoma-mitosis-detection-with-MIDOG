"""Confidence-ranked point AP and its specimen-bootstrap traces."""
import numpy as np


def point_ap(cases,radius_um=7.5):
    """Confidence-ranked, one-to-one greedy centroid AP across specimens."""
    remaining={};rows=[];total=0
    for case_id,case in enumerate(cases):
        spacing=np.asarray(case['spacing_um'],float)
        gt=np.asarray(case['gt_xy'],float).reshape(-1,2)*spacing
        remaining[case_id]=set(range(len(gt)));total+=len(gt)
        for index,p in enumerate(case['predictions']):
            rows.append((float(p[2]),case_id,index,np.asarray(p[:2],float)*spacing,gt))
    if total==0:return None
    # Canonical spatial order makes matching independent of input order on ties.
    # AP is updated only after the whole equal-score group, so an arbitrary
    # TP-before-FP ordering cannot inflate AP.
    rows.sort(key=lambda r:(-r[0],r[1],float(r[3][0]),float(r[3][1])))
    tp=0;fp=0;recalls=[0.];precisions=[1.];start=0
    while start<len(rows):
        end=start+1
        while end<len(rows) and rows[end][0]==rows[start][0]:end+=1
        for _,case_id,_,point,gt in rows[start:end]:
            matches=remaining[case_id]
            if matches:
                distances=[(float(np.linalg.norm(gt[j]-point)),j) for j in matches]
                distance,j=min(distances)
                if distance<=radius_um:matches.remove(j);tp+=1
                else:fp+=1
            else:fp+=1
        recalls.append(tp/total);precisions.append(tp/(tp+fp))
        start=end
    # All-points interpolated precision envelope; exact at every distinct recall.
    p=np.asarray(precisions,float)
    for i in range(len(p)-2,-1,-1):p[i]=max(p[i],p[i+1])
    r=np.asarray(recalls,float)
    return float(np.sum((r[1:]-r[:-1])*p[1:]))


def point_trace(case):
    spacing = np.asarray(case["spacing_um"])
    truth = np.asarray(case["gt_xy"]).reshape(-1,2)*spacing
    remaining = set(range(len(truth)))
    scores, matches = [], []
    for p in sorted(case["predictions"], key=lambda p: (-p[2], p[0], p[1])):
        scores.append(p[2])
        distance, index = min(((np.linalg.norm(truth[j]-spacing*p[:2]),j) for j in remaining),
                              default=(np.inf,-1))
        matches.append(distance<=7.5)
        if matches[-1]:
            remaining.remove(index)
    return np.array(scores), np.array(matches, dtype=bool)


def resampled_ap(traces, ids, n_gt, point):
    if not n_gt:
        return np.nan
    scores = np.concatenate([traces[i][0] for i in ids])
    if not len(scores):
        return 0.
    match = np.concatenate([traces[i][1] for i in ids])
    order = np.argsort(-scores,kind="stable")
    tp = np.cumsum(match[order])
    n = np.arange(1,len(tp)+1)
    if point:
        ends = np.r_[scores[order][:-1] != scores[order][1:], True]
        tp, n = tp[ends], n[ends]
    recall = tp/n_gt
    precision = np.maximum.accumulate((tp/n)[::-1])[::-1]
    if point:
        return float(np.diff(np.r_[0.,recall]) @ precision)
    idx = np.searchsorted(recall,np.arange(0,1.01,.01),side="left")
    return float(precision[idx[idx<len(tp)]].sum()/101)
