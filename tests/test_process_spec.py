"""Geometry/formula software tests; no physical machining measurements."""
from pathlib import Path
import json
import subprocess

import pytest

ROOT=Path(__file__).parents[1]


def node_json(code):
    result=subprocess.run(["node","-e",code],cwd=ROOT,text=True,capture_output=True,check=True)
    return json.loads(result.stdout)


def test_quantitative_known_signal_and_metrics():
    result=node_json("""
const fs=require('fs'),vm=require('vm');
vm.runInThisContext(fs.readFileSync('web/cnc_quantitative.js','utf8'));
const d={n_samples:2,force_summary:{Fx_N:{mean:3,rms:5,min:-1,max:7}}};
const seq=[{estimated_wear_um:null,reference_wear_um:1},{estimated_wear_um:2,reference_wear_um:1},{estimated_wear_um:4,reference_wear_um:2}];
console.log(JSON.stringify(cncQuantitativeValues(d,seq,2,'Fx_N')));
""")
    assert result["std"]==4 and result["p2p"]==8
    assert result["crest_abs"]==pytest.approx(1.4)
    assert result["mae"]==1.5 and result["rmse"]==pytest.approx(2.5**.5)
    assert result["n_metrics"]==2 and result["n_samples"]==2


def test_quantitative_does_not_invent_absent_stats_or_warmup_metrics():
    result=node_json("""
const fs=require('fs'),vm=require('vm');
vm.runInThisContext(fs.readFileSync('web/cnc_quantitative.js','utf8'));
console.log(JSON.stringify(cncQuantitativeValues({force_summary:{Fxy_N:{rms:5}}},[],0,'Fxy_N')));
""")
    assert result["rms"]==5
    assert result["mean"] is None and result["std"] is None
    assert result["p2p"] is None and result["crest_abs"] is None
    assert result["mae"] is None and result["rmse"] is None


def test_heart_geometry_removal_pause_replacement_and_scan_are_separate():
    result=node_json("""
const fs=require('fs'),vm=require('vm');
(async()=>{
 const bytes=fs.readFileSync('web/vendor/three.module.min.js');
 const T=await import('data:text/javascript;base64,'+bytes.toString('base64'));
 vm.runInThisContext(fs.readFileSync('web/cnc_process.js','utf8'));
 const data={cut_id:1,reference_wear_um:50,estimated_wear_um:40};
 const scene=new T.Scene(),table=new T.Group(),tool=new T.Group(),rotating=new T.Group();
 scene.add(table,tool);tool.add(rotating);tool.position.set(0,3.66,.1);
 const original=new T.Mesh(new T.BoxGeometry(1.64,.43,1.15),new T.MeshBasicMaterial());table.add(original);
 const api=createCncProcess({THREE:T,scene,tableAssembly:table,toolCarrier:tool,rotating,workpiece:original,pickables:[],getData:()=>data,demoDurationSeconds:3});
 const point0=api.heartPath(0),pointEnd=api.heartPath(2*Math.PI);
 const replaceEarly=api.replaceStock();api.startCut();api.update(.2,1);api.pauseCut();
 const paused=api.diagnostics().progress;api.update(.2,2);const pauseStable=api.diagnostics().progress===paused;
 api.startCut();for(let i=0;i<40;i++)api.update(.1,i);
 const done=api.diagnostics(),heights=Array.from(api.stockMesh.instanceMatrix.array);
 const scan=api.scanTool();const dataUnchanged=JSON.stringify(data)===JSON.stringify({cut_id:1,reference_wear_um:50,estimated_wear_um:40});
 const replaced=api.replaceStock(),fresh=api.diagnostics();
 data.reference_wear_um=null;data.estimated_wear_um=null;const unknown=api.scanTool();
 api.dispose();
 console.log(JSON.stringify({point0,pointEnd,replaceEarly,pauseStable,done,scan,dataUnchanged,replaced,fresh,unknown,disposed:api.diagnostics().disposed}));
})().catch(e=>{console.error(e);process.exit(1)});
""")
    assert result["point0"]["x"]==pytest.approx(result["pointEnd"]["x"],abs=1e-10)
    assert result["point0"]["z"]==pytest.approx(result["pointEnd"]["z"],abs=1e-10)
    assert not result["replaceEarly"] and result["pauseStable"]
    assert result["done"]["completed"] and result["done"]["removed_cell_count"]>0
    assert result["done"]["physical_volume_computed"] is False
    assert result["scan"]["wear_um"]==50 and result["scan"]["wear_source"]=="measured_reference"
    assert result["dataUnchanged"] and result["replaced"]
    assert result["fresh"]["stock_id"]==2 and result["fresh"]["removed_cell_count"]==0
    assert result["unknown"]["wear_um"] is None and result["unknown"]["visual_level"]==0
    assert result["disposed"]


def test_external_timeline_seek_rewinds_stock_and_does_not_double_advance():
    result=node_json("""
const fs=require('fs'),vm=require('vm');
(async()=>{
 const T=await import('data:text/javascript;base64,'+fs.readFileSync('web/vendor/three.module.min.js').toString('base64'));
 vm.runInThisContext(fs.readFileSync('web/cnc_process.js','utf8'));
 const api=createCncProcess({THREE:T,scene:new T.Scene(),tableAssembly:new T.Group(),externalClock:()=>true});
 api.seekProgress(.8,true);const forward=api.diagnostics();api.update(.25,1);
 const stable=api.diagnostics().progress;api.seekProgress(.1,false);const backward=api.diagnostics();
 api.seekProgress(1,true);const done=api.diagnostics();const replaced=api.replaceStock();
 console.log(JSON.stringify({forward,stable,backward,done,replaced}));api.dispose();
})().catch(e=>{console.error(e);process.exit(1)});
""")
    assert result['stable']==.8
    assert result['backward']['progress']==.1
    assert result['backward']['status']=='paused'
    assert result['backward']['removed_cell_count']<result['forward']['removed_cell_count']
    assert result['done']['completed'] and result['replaced']
