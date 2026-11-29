"""Ground power symbols with distinct names for the three electrical domains."""
import copy
from sexpr import child, children, parse, prop


GROUND_NAMES={'GND','USB_H_GND','X10A_GND'}


def ground_definitions(standard_ground):
    definitions={}
    for name in sorted(GROUND_NAMES):
        symbol=copy.deepcopy(standard_ground);symbol[1]=name
        prop(symbol,'Value')[2]=name
        if name!='GND':prop(symbol,'Description')[2]='Ground reference for '+name
        for group in children(symbol,'symbol'):
            group[1]=name+str(group[1])[3:]
        definitions[name]=symbol
    return definitions


def ground_symbols(items, sheet_name, sheet_uuid, root_uuid):
    from build_design import effects, uid
    page={'controller':1,'p1p2':2,'x10a':3,'io':4,'usb':5}[sheet_name]
    labels=[n for n in items if n[0] in ['global_label','label']]
    grounds=sorted((n for n in labels if str(n[1]) in GROUND_NAMES),
                   key=lambda n:str(child(n,'uuid')[1]))
    replacements={}
    occupied={str(prop(n,'Reference')[2]) for n in items if n[0]=='symbol'}
    for index,label in enumerate(grounds,1):
        name=str(label[1])
        x,y,angle=map(float,child(label,'at')[1:])
        # Turn the symbol outward at closely spaced connector/IC pin banks.
        # Elsewhere use the conventional downward orientation.
        dense=any(str(n[1]) not in GROUND_NAMES and
                  abs(float(child(n,'at')[1])-x)<=2.54 and
                  0<round(abs(float(child(n,'at')[2])-y),4)<=5.08 for n in labels)
        rotation=int((angle+90)%360) if dense and angle in [0,180] else 0
        ref=f'#PWR{page:02d}{index:02d}'
        while ref in occupied:
            index+=1;ref=f'#PWR{page:02d}{index:02d}'
        occupied.add(ref)
        ident=uid(sheet_name+':ground:'+str(child(label,'uuid')[1]))
        path='/'+root_uuid+('/'+sheet_uuid if sheet_name!='controller' else '')
        replacements[str(child(label,'uuid')[1])]=parse(f'''(symbol
          (lib_id "Altherma:{name}") (at {x} {y} {rotation}) (unit 1)
          (exclude_from_sim no) (in_bom no) (on_board no) (dnp no)
          (uuid "{ident}")
          (property "Reference" "{ref}" (at {x} {y} 0) {effects(1,'(hide yes)')})
          (property "Value" "{name}" (at {x} {y+5.08} 0) {effects(.9,'(hide yes)' if name=='GND' else '')})
          (property "Footprint" "" (at {x} {y} 0) {effects(1,'(hide yes)')})
          (property "Datasheet" "" (at {x} {y} 0) {effects(1,'(hide yes)')})
          (pin "1" (uuid "{uid(ident+':pin1')}"))
          (instances (project "altherma" (path "{path}" (reference "{ref}") (unit 1)))))''')
    return [replacements.get(str(child(n,'uuid')[1]),n)
            if child(n,'uuid') else n for n in items],len(grounds)
