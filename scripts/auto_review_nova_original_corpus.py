"""Preanálisis automático, privado y no aprobatorio del corpus NOVA."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from nova_g0.corpus_auto_review import DEFAULT_THRESHOLD, audit_corpus, write_report
DEFAULT_OUTPUT=Path.home()/".nova/reviews/automatic-corpus-review.json"
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold",type=float,default=DEFAULT_THRESHOLD)
    parser.add_argument("--output",type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument("--no-save",action="store_true")
    args=parser.parse_args()
    report=audit_corpus(args.threshold)
    if not args.no_save: print("Informe privado guardado:",write_report(report,args.output))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    print("PREANÁLISIS COMPLETADO | APROBACIONES HUMANAS: NINGUNA | ENTRENAMIENTO: NO INICIADO")
if __name__=="__main__": main()
