"""Benchmark local personalization using an exported confirmed guide record."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services import stitching_guides as guides,stitching_llm
from app.services.product_library import CATALOGUE


def evaluate(record):
    locked=record['guide']['locked_project']
    product=next(p for p in CATALOGUE if p['id']==locked['product'])
    recipe=guides.recipe_for(product);tips=guides.tips_for(product['family'],locked['fabric'])
    scale=record['guide']['limitations'][0]
    baseline=guides.render(locked,recipe,tips,guides.stored_choice(recipe,tips),scale)
    start=perf_counter();choice,metrics=stitching_llm.generate(locked,recipe,tips)
    personalized=None;validation_error=None
    if choice is not None:
        try:personalized=guides.render(locked,recipe,tips,choice,scale)
        except (ValueError,TypeError,KeyError) as exc:validation_error=str(exc)
    comparison=None
    if personalized:
        def words(guide):return round(sum(len(s['instruction'].split()) for s in guide['steps'])/len(guide['steps']),2)
        comparison=dict(complete_steps=len(personalized['steps'])==len(baseline['steps']),
            same_order=[s['id'] for s in personalized['steps']]==[s['id'] for s in baseline['steps']],
            exact_locked_facts=personalized['locked_project']==baseline['locked_project'],
            exact_materials=personalized['materials']==baseline['materials'],
            stored_mean_words_per_step=words(baseline),personalized_mean_words_per_step=words(personalized),
            readability_note='Word count is a descriptive proxy, not a human readability study.')
    return dict(product=product['id'],elapsed_seconds=round(perf_counter()-start,3),metrics=metrics,
        validation_error=validation_error,comparison=comparison,personalized=personalized,
        stored=baseline,memory_note='Client RSS is not model RAM; sample Ollama processes separately.',physical_sewing_validated=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=evaluate(json.loads(args.input.read_text(encoding='utf-8')))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({key:result[key] for key in ('product','elapsed_seconds','metrics','validation_error','comparison')}))
