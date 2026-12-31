"""Physical point evaluation; use pinned evalutils scorer rather than approximate it."""
import numpy as np

from . import _evalutils_scorers as _ref

def point_metrics(gt_xy,pred_xy,spacing_um,radius_um=7.5):
    gt=np.asarray(gt_xy,dtype=float).reshape(-1,2);pred=np.asarray(pred_xy,dtype=float).reshape(-1,2)
    spacing=np.asarray(spacing_um,dtype=float)
    if spacing.shape!=(2,) or not np.all(np.isfinite(spacing)) or np.any(spacing<=0):raise ValueError('Positive finite x/y spacing required')
    if radius_um<=0 or not np.isfinite(radius_um):raise ValueError('Invalid matching radius')
    if not np.all(np.isfinite(gt)) or not np.all(np.isfinite(pred)):raise ValueError('Non-finite centers')
    score=_ref.score_detection(ground_truth=(gt*spacing).tolist(),predictions=(pred*spacing).tolist(),radius=radius_um)
    tp,fp,fn=score.true_positives,score.false_positives,score.false_negatives
    return {'TP':tp,'FP':fp,'FN':fn,'FP_plus_FN':fp+fn,'ground_truth':len(gt),'predicted':len(pred),'absolute_count_error':abs(len(pred)-len(gt)),'count_bias':len(pred)-len(gt),'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,'F1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None}

def aggregate(cases):
    if not cases:raise ValueError('No evaluated cases')
    tp=sum(c['TP'] for c in cases);fp=sum(c['FP'] for c in cases);fn=sum(c['FN'] for c in cases)
    return {'specimens':len(cases),'TP':tp,'FP':fp,'FN':fn,'count_MAE':float(np.mean([c['absolute_count_error'] for c in cases])),'count_bias':float(np.mean([c['count_bias'] for c in cases])),'pooled_precision':tp/(tp+fp) if tp+fp else None,'pooled_recall':tp/(tp+fn) if tp+fn else None,'pooled_F1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,'both_empty_specimens':sum(c['ground_truth']==c['predicted']==0 for c in cases)}

def distance_nms(points,scores,radius):
    """Deterministic score-descending NMS; equal scores keep original index order."""
    p=np.asarray(points,dtype=float).reshape(-1,2);s=np.asarray(scores,dtype=float)
    if len(p)!=len(s) or not np.isfinite(radius) or radius<=0:raise ValueError('Invalid NMS input')
    if not np.all(np.isfinite(p)) or not np.all(np.isfinite(s)):raise ValueError('Nonfinite NMS input')
    order=np.argsort(-s,kind='stable');keep=[];grid={}
    for idx in order:
        x,y=p[idx];cell=(int(np.floor(x/radius)),int(np.floor(y/radius)))
        candidates=[j for dx in [-1,0,1] for dy in [-1,0,1] for j in grid.get((cell[0]+dx,cell[1]+dy),[])]
        if any(np.sum((p[j]-p[idx])**2)<=radius**2 for j in candidates):continue
        keep.append(int(idx));grid.setdefault(cell,[]).append(int(idx))
    return keep
