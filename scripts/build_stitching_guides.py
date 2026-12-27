"""Reviewed wording for the 10 active families; no claim of sewn-sample testing."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def step(title,panels,standard,beginner):
    return dict(title=title,panels=panels,variants=dict(standard=standard,beginner=beginner))


def build():
    tote=[
        step('Prepare body panels',['P1'],'Place the body pair right sides together; align the sides and bottom.',
             'The right side is the face you want outside. Put those faces together and match the body edges.'),
        step('Join the body',['P1'],'Sew the sides and bottom using the listed P1 seam allowance. Leave the top open.',
             'Pin or clip the body sides and bottom. Sew those edges at the listed allowance; keep the top opening free.'),
        step('Finish and turn',['P1'],'Finish the raw side and bottom seam edges against fraying. Turn the bag right side out.',
             'Secure loose seam edges with a suitable edge stitch. Turn the bag through its open top and gently shape the corners.'),
        step('Finish the top',['P1'],'Fold the opening edge twice within its total listed edge allowance; stitch the folded edge.',
             'Press a narrow fold, then fold again so the raw top edge is hidden. Keep both folds inside the listed total allowance.'),
        step('Prepare flat handles',['P2'],'Turn each handle long edge under by its listed allowance and topstitch. Finish the short ends within their allowances.',
             'Use the supplied handle pair as flat straps. Fold each long edge to the wrong side by its allowance and secure the fold; finish the ends too.'),
        step('Attach the handles',['P1','P2'],'Position handle ends symmetrically inside the body opening. Secure every end with reinforced stitching; test only light loads.',
             'Pin the handle ends to the inside rim without twisting the straps. Reinforce the attachments and test their strength gently before use.'),
        step('Final inspection',['P1','P2'],'Check the opening, seam security, handle attachments and finished dimensions against the catalogue.',
             'Look for missed stitches, raw edges and weak attachments. Check the size on the real bag; the digital preview does not verify strength.')]
    pouch=[
        step('Check zipper and body pair',['P1'],'Identify the top edge on both body panels and check the listed zipper against the opening.',
             'Lay out the body pair and required zipper. Check which edges form the opening before sewing; do not alter the recorded panel sizes.'),
        step('Attach first zipper side',['P1'],'Place one zipper tape right sides together with the first body top edge. Stitch within the listed allowance.',
             'Pin one zipper tape face down along the first body top edge. Keep the teeth clear of the seam; use a zipper foot if machine sewing.'),
        step('Attach the second body',['P1'],'Attach the remaining zipper tape to the second body top edge at the same listed allowance.',
             'Match the other body panel to the free zipper tape, right sides together. Sew it evenly and check that both ends align.'),
        step('Test the opening',['P1'],'Press away from the zipper as the fabric label permits. Test the zipper, then leave it partly open.',
             'Move fabric away from the teeth and test the slider. Leave the zipper partly open so you can turn the pouch later.'),
        step('Join the remaining edges',['P1'],'Place body right sides together and join the sides and bottom at the listed allowance. Avoid sewing through metal zipper parts.',
             'Align the body pair face to face. Pin and sew the side and bottom seams, keeping the zipper opening clear and avoiding hard zipper parts.'),
        step('Finish and turn',['P1'],'Finish raw seams against fraying, turn through the zipper and inspect the opening and corners.',
             'Secure fraying seam edges with a suitable finish. Turn through the open zipper, shape gently and check seams and finished dimensions.')]
    cushion=[
        step('Identify the envelope pieces',['P1','P2'],'Set out the front and the back pair. Mark one opening edge on each back panel.',
             'P1 is the front. The P2 pair forms the overlapping back; identify their opening edges before folding anything.'),
        step('Hem back opening edges',['P2'],'Double-fold each back opening edge within its listed total allowance and stitch it flat.',
             'Hide the raw edge with two narrow folds. Keep both folds within the listed allowance and sew along the inner fold.'),
        step('Arrange the envelope',['P1','P2'],'Place the front right side up. Lay the backs right side down, overlap the hemmed edges and align outer raw edges with the front.',
             'Lay P1 face up. Place both P2 pieces face down on it, with their finished opening edges overlapping in the middle. Match the outside edges.'),
        step('Join the perimeter',['P1','P2'],'Pin all layers and sew the outside perimeter at the listed allowance, catching the overlapping back ends.',
             'Clip the outside edges together. Sew around the cover at the stated allowance; make sure the back overlap is secured at both sides.'),
        step('Finish and inspect',['P1','P2'],'Finish raw seams, turn through the envelope and check fit before inserting the intended cushion.',
             'Secure the raw seam edges, turn through the back opening and gently shape the corners. Check the actual insert fit without forcing it.')]
    turned=[
        step('Align the pair',['P1'],'Place the front/back pair right sides together and match the outer edges.',
             'Put the faces you want visible against each other. Match the panel edges and hold them with pins or clips.'),
        step('Mark a turning opening',['P1'],'Mark an unsewn opening along a straight edge; keep the rest of the seam at the listed allowance.',
             'Choose a straight edge and mark a gap large enough to turn the fabric. This gap stays open while the remaining edges are sewn.'),
        step('Sew the perimeter',['P1'],'Sew at the listed allowance, leaving the marked turning opening unsewn.',
             'Sew around the panel edges at the stated allowance. Stop at the opening marks and secure the thread ends.'),
        step('Turn and press',['P1'],'Trim only excess corner allowance without cutting stitches. Turn through the opening and press as the label permits.',
             'Reduce bulky corner allowance carefully, keeping the seam intact. Turn right side out and gently shape the corners; use suitable pressing heat.'),
        step('Close and finish',['P1'],'Turn the opening allowance inward and close it securely. Check edges and finished dimensions.',
             'Fold the gap edges inward on the seam line and secure them with a closing stitch. Check for loose threads and compare the real size to the listed dimensions.')]
    hemmed=[
        step('Prepare the flat panel',['P1'],'Lay the panel flat, check its grain and confirm the listed double-fold edge allowance.',
             'Smooth the fabric without stretching it. The cut size includes the listed total allowance for finishing each edge.'),
        step('Prepare opposite edges',['P1'],'Double-fold one pair of opposite edges within the total listed allowance; press or pin the folds.',
             'Turn a narrow edge under, then fold again to hide the raw edge. Keep the combined folds inside the allowance; repeat on the opposite side.'),
        step('Secure the first hems',['P1'],'Stitch the prepared folds without stretching the panel.',
             'Sew close to the inner folded edge so it stays closed. Guide the cloth gently instead of pulling it.'),
        step('Finish the remaining edges',['P1'],'Double-fold and stitch the remaining edge pair within their allowances. Keep corners flat.',
             'Repeat the same finishing method on the other two edges. Arrange the corner folds neatly before stitching them down.'),
        step('Inspect the finish',['P1'],'Check the hems, fraying and finished dimensions. Press only as the garment care label permits.',
             'Check that raw edges are covered and stitches are secure. Measure the real piece and use a pressing temperature suitable for the fabric.')]
    patch=[
        step('Check the patch',['P1'],'Confirm the panel ID, cut size and joining allowance before marking.',
             'Lay the patch flat and compare it with the locked panel list. Do not trim it below the recorded cut dimensions.'),
        step('Mark joining references',['P1'],'Mark the seam reference within the listed allowance on the wrong side.',
             'Use a removable fabric marker to show where a future joining seam belongs. Leave the full allowance available.'),
        step('Preserve the edges',['P1'],'Keep the joining allowances available. Control fraying within the allowance without reducing the panel size.',
             'If the edges fray, secure them with a suitable edge finish inside the allowance. Do not consume fabric needed for joining.'),
        step('Label for later assembly',['P1'],'Store the patch flat with its panel ID and dimensions. Join only after the receiving layout is reviewed.',
             'Keep the prepared patch labelled and flat. It is a patchwork component; a separate verified layout is needed before attaching it to another item.')]
    recipes={}
    for families,steps in [(['tote','mini_tote'],tote),(['zipper_pouch'],pouch),(['cushion_cover'],cushion),
                           (['placemat','coaster','bookmark'],turned),(['scarf','table_runner'],hemmed),(['patchwork_patch'],patch)]:
        for family in families:
            recipes[family]=dict(version=1,review_status='engineering_content_review_no_sewn_sample',
                review_checks=['ordered_complete_assembly','panel_ids_and_quantities','edge_allowance_consistency','no_extra_pattern_measurements'],
                tools=['Fabric scissors','Ruler and removable fabric marker','Pins or clips','Sewing needle or machine','Fabric-appropriate pressing equipment']+(['Zipper foot (if machine sewing)'] if family=='zipper_pouch' else []),
                preparation=['Verify all labelled cut pieces against the locked panel list before sewing.',
                    'Check fabric care, stability, fraying and condition; test the stitch and pressing settings on scrap.',
                    'If washing, pressing or corrections change dimensions, return to measurement and cutting review before sewing.'],
                steps=[dict(id='S'+str(i),**s) for i,s in enumerate(steps,1)])
    tips={
        'care':dict(text='Follow the original garment care label and test pressing on scrap first.',fabrics=['all']),
        'denim_bulk':dict(text='Denim seams can be bulky. Use equipment suitable for the weight and test layered seams on scrap; do not force the machine.',fabrics=['denim']),
        'cotton_stability':dict(text='Cotton appearance does not prove a stable weave. Check stretch and shrinkage; remeasure if preparation changes the fabric.',fabrics=['cotton','cotton_mixed']),
        'synthetic_heat':dict(text='Polyester may be heat-sensitive. Test a suitable pressing setting on scrap and avoid heat damage.',fabrics=['polyester']),
        'delicate_edges':dict(text='Silk and viscose can slip or fray. Handle gently, use suitable pins or clips, and test seam finishing on scrap.',fabrics=['silk','viscose']),
        'wool_care':dict(text='Wool can shrink or felt. Follow the care label and test pressing without distorting the cloth.',fabrics=['wool']),
        'unknown':dict(text='Fabric is uncertain. Check the label, stretch, strength and fraying before using the guide; appearance is not composition verification.',fabrics=['unknown']),
        'light_load':dict(text='These unreinforced tote prototypes are for light use. Check handle attachment strength; no load rating has been tested.',fabrics=['all'],families=['tote','mini_tote']),
        'decorative':dict(text='This decorative textile has no tested heat-protection or absorbency rating.',fabrics=['all'],families=['coaster','placemat'])}
    data=dict(version=1,language='en',physical_sewing_validated=False,recipes=recipes,tips=tips,
        limitations=['Digital cutting dimensions and mockups do not verify sewn fit, grain, strength or construction.',
            'Quick/manual measurement limitations remain applicable. Inspect the real garment before cutting or sewing.',
            'Stored instructions have been reviewed for data consistency, not independently sewn or certified.'])
    (ROOT/'config/stitching_guides.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print(f'Saved {len(recipes)} reviewed English recipe drafts covering all active sizes.')


if __name__=='__main__':build()
