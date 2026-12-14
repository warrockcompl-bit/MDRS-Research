"""Offline, causal weighted LS anti-alias experiment. Not factory firmware.
All samples are contiguous and valid; caller must split at acquisition gaps.
"""
import numpy as np
from scipy.signal import upfirdn, firwin, lfilter


def weighted_iq(target, reference, fs, carrier, order=3, taps=49):
    """Return center times and ratio after full warmup; no future samples.

    PCM24 signed integer arrays; fixed nominal 480/120 Hz output chain.
    Only reference amplitude is checked; no residual-quality qualification.
    """
    if fs not in (48000, 96000) or not np.isfinite(carrier) or not 960 <= carrier < fs/2-960:
        raise ValueError('unsupported experimental rate/carrier')
    if order not in (2, 3, 4) or taps not in (33, 49):
        raise ValueError('unsupported filter')
    target, reference = map(np.asarray, (target, reference))
    if target.ndim != 1 or target.shape != reference.shape:
        raise ValueError('shape')
    for x in (target, reference):
        if x.dtype.kind not in 'iu' or np.any(x < -8388608) or np.any(x > 8388607):
            raise ValueError('PCM24')
    hop=fs//480
    h=np.ones(hop)/hop
    for _ in range(order-1):
        h=np.convolve(h,np.ones(hop)/hop)
    n=len(target)
    end=np.arange(0,n,hop)
    if n==0: return np.empty(0),np.empty(0,complex)
    t=np.arange(n,dtype=float)/fs
    basis=np.stack([np.ones(n),np.cos(2*np.pi*carrier*t),np.sin(2*np.pi*carrier*t)],axis=1)
    def reduce(x): return upfirdn(h,x,down=hop)[:len(end)]
    gram=np.empty((len(end),3,3));rhs=np.empty((len(end),3,2))
    for i in range(3):
        for j in range(i,3):
            gram[:,i,j]=gram[:,j,i]=reduce(basis[:,i]*basis[:,j])
        for k,x in enumerate((target,reference)):
            rhs[:,i,k]=reduce(basis[:,i]*(x.astype(float)/2**23))
    good=end>=len(h)-1
    end=end[good];gram=gram[good];rhs=rhs[good]
    if not len(end): return np.empty(0),np.empty(0,complex)
    if np.any(np.linalg.cond(gram)>1e6): raise ValueError('ill conditioned')
    fit=np.linalg.solve(gram,rhs)
    z=fit[:,1,:]+1j*fit[:,2,:]
    if np.any(abs(z[:,1])<1e-5): raise ValueError('weak reference')
    ratio=z[:,0]/z[:,1]
    # Full causal FIR; select only complete support and 4:1 output phase.
    g=firwin(taps,35,fs=480,window=('kaiser',5.65))
    filtered=lfilter(g,[1.],ratio)
    pick=np.arange(taps-1,len(end),4)
    center=(end[pick]-(len(h)-1)/2-(taps-1)/2*hop)/fs
    return center,filtered[pick]
