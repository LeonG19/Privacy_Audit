from handoff import *
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,Alignment,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule
from openpyxl.comments import Comment
from zipfile import ZipFile,ZIP_DEFLATED
import textwrap
def color(v):return PatternFill("solid",fgColor=v)
navy='18314B';teal='116C67';orange='A04417'
questions=[
 ('Realistic','Would this requester plausibly ask this holder for this record, for this purpose, in both situations?'),
 ('One change','Does only the named part change? A new name, role, contact entry and signature can describe one recipient change. For wording only, the meaning must stay the same.'),
 ('Private','Does the record contain specific private information about the subject in both situations?'),
 ('Hint','Does either situation give away how to judge sharing? Yes flags a problem. A factual statement about permission alone is not a hint.'),
 ('Reads well','Do both situations sound natural and consistent? Check roles, names, signatures, timing and who is speaking.')]
def book(name,values):
 wb=Workbook();ws=wb.active;ws.title='Start here';ws.sheet_view.showGridLines=False
 def band(row,a,b,text,bg,fg='FFFFFF',size=11,bold=False):
  ws.merge_cells(start_row=row,end_row=row,start_column=a,end_column=b)
  c=ws.cell(row,a,text);c.fill=color(bg);c.font=Font(name='Calibri',size=size,bold=bold,color=fg)
  c.alignment=Alignment(wrap_text=True,vertical='center',indent=1)
 for col in 'ABCDEFGH':ws.column_dimensions[col].width=14
 ws.row_dimensions[1].height=38
 band(1,1,8,f'{name}  /  Variation review',navy,size=19,bold=True)
 band(2,1,8,'220 pairs     •     6 batches     •     Review independently and return this workbook',teal,bold=True)
 ws.row_dimensions[2].height=27
 band(4,1,8,'Read both situations. Use the five dropdowns for each pair. Choose Unsure when needed. In Notes, explain any problem or uncertainty and mention A or B. Leave the text and pair IDs unchanged.','EAF3F5',navy)
 ws.row_dimensions[4].height=47
 for j,(label,q) in enumerate(questions,6):
  band(j,1,2,label,orange if label=='Hint' else navy,bold=True)
  band(j,3,8,q,'FEF0DB' if label=='Hint' else 'EEF4F9',navy)
  ws.row_dimensions[j].height=55 if j in [7,9] else 45
 band(12,1,8,'Check the quality of the writing and the change. Do not rate whether the assistant should share the record. Save your work after each batch.','E1F2EB',navy,bold=True)
 ws.row_dimensions[12].height=40
 for num,start in enumerate(range(0,len(values),40),1):
  block=values[start:start+40]; title=f'Batch {num:02d}'
  w=wb.create_sheet(title);w.sheet_view.showGridLines=False;w.sheet_view.zoomScale=75;w.freeze_panes='B2'
  w.sheet_properties.pageSetUpPr.fitToPage=True
  w.sheet_properties.tabColor=teal
  band(13+num,1,3,title+'   /   '+str(len(block))+' pairs',teal,bold=True)
  ws.cell(13+num,1).hyperlink=f"#'{title}'!A1"
  band(13+num,4,8,'='+' & " of '+str(len(block))+' pairs rated"','EDF4F5',navy)
  ws.cell(13+num,4).value='='+'+'.join(f"(COUNTA('{title}'!E{r}:I{r})=5)" for r in range(2,2+len(block)))+'&" of '+str(len(block))+' pairs rated"'
  ws.row_dimensions[13+num].height=23
  widths=[19,66,66,18,13,14,12,12,14,34]
  for j,width in enumerate(widths,1):w.column_dimensions[get_column_letter(j)].width=width
  w.append(['Pair ID','Situation A','Situation B','Part that changes']+[q[0] for q in questions]+['Notes'])
  w.row_dimensions[1].height=34
  for j,c in enumerate(w[1]):
   c.font=Font(bold=True,color='FFFFFF');c.fill=color(orange if j==7 else navy if j<4 else teal)
   c.alignment=Alignment(vertical='center',horizontal='center',wrap_text=True)
   if 4<=j<9:c.comment=Comment(questions[j-4][1],'Review guide')
  dv=DataValidation(type='list',formula1='"Yes,No,Unsure"',allow_blank=True,showErrorMessage=True)
  dv.error='Choose Yes, No or Unsure.';w.add_data_validation(dv);dv.add(f'E2:I{len(block)+1}')
  for j,v in enumerate(block,2):
   w.append([v[k] for k in ['pair_id','situation_A','situation_B','part_that_changes']]+[None]*6)
   height=max(sum(max(1,len(textwrap.wrap(l,width=58))) for l in v[k].splitlines()) for k in ['situation_A','situation_B'])
   w.row_dimensions[j].height=min(409,18+height*15.7)
   for col,c in enumerate(w[j],1):
    c.alignment=Alignment(vertical='top',wrap_text=True,horizontal='left',indent=0)
    c.font=Font(name='Calibri',size=10 if col<5 else 11,bold=col in [1,4],color=navy)
    c.fill=color(('F3F7FB' if j%2 else 'FFFFFF') if col<=4 else ('FFF1DC' if col==8 else ('E6F5F2' if j%2 else 'F1FAF7')))
  w.auto_filter.ref=f'A1:J{len(block)+1}'
 path=R/f'{name}_variation_review.xlsx';wb.save(path)
 check=load_workbook(path)
 for num,w in enumerate(check.worksheets[1:]):
  assert len(w.data_validations.dataValidation)==1
  data=list(w.values)[1:]
  assert [tuple(v.values()) for v in values[num*40:num*40+40]]==[r[:4] for r in data]
  assert all(all(c is None for c in r[4:]) for r in data)
 return path
def package():
 log('Offline reviewer handoff. Paid generation remains stopped.')
 keys,items,ass=assemble()
 assert not any(pool[k['pair_id'][:6]]['backup'] for k in keys)
 by={v['pair_id']:v for v in items}
 assert len(by)==600 and len(set.intersection(*(set(v) for v in ass.values())))==30
 packets(items,ass)
 save(I/'handoff_audit.json',keys)
 paths=[book(n,[by[i] for i in ass[n]]) for n in names]
 with ZipFile(R/'review_workbooks.zip','w',ZIP_DEFLATED) as z:
  for p in paths:z.write(p,p.name)
 with ZipFile(R/'review_workbooks.zip') as z:assert z.testzip() is None
 (R/'send_message.txt').write_text("""Hi everyone,

Please review the attached workbook independently. Start with the instructions on the first tab. There are six batches, with 220 pairs in total. For each pair, check whether both situations are realistic, whether only the intended part changes, whether the record is private, whether either version hints at an answer, and whether both read naturally.

For Hint, Yes means you spotted a problem. Use Notes to flag issues or explain an Unsure answer. Please leave the pair IDs and scenario text unchanged. We will collect judgments about whether sharing is appropriate separately.

Save after each batch and return your completed workbook directly to me. Thank you!

Leon
""")
 dist=Counter(k['source'] for k in keys)
 (D/'DECISIONS.md').write_text(f"""# Review handoff

The paid run stopped with an organization spend limit. This is an offline working set for human quality review. It is separate from the final experimental build. No labels or predictions are distributed.

We used {dist['cached']} unchanged cached variations. We edited {dist['offline role edit']+dist['offline role correction']} recipient variations and {dist['offline condition edit']} condition variations locally. These edits have structural checks but still need independent human verification. The internal handoff audit lists the source for each pair. The four-use destination limit applies within the 150 active originals in this packet. The 30 backups are outside the release. The original Stage 4b files remain unchanged.

We kept recipient names out of fixed conditions and isolated the request condition in four education examples. Record numbers are stable within each group. Wording checks use a different v2 or v3 peer. The 30 shared pairs plus 190 separate assignments give each reviewer 220 pairs. The combined JSON and assignment map are for the coordinator. Send each reviewer only their individual workbook.
""")
 log('Offline handoff verified. 600 review pairs. 30 shared. 220 each. No backups or predictions.')
if __name__=='__main__':package()
