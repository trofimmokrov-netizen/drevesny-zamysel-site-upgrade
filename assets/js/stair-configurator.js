(function(){
"use strict";
var canvas=document.getElementById("stairCanvas"),wrap=document.getElementById("canvasWrap"),errorBox=document.getElementById("canvasError");
function showCanvasFailure(){if(wrap)wrap.setAttribute("aria-busy","false");var loading=document.getElementById("canvasLoading");if(loading)loading.hidden=true;if(errorBox)errorBox.hidden=false;}
if(!window.THREE||!window.StairWood||!window.createStairMotion){showCanvasFailure();return;}
var footprintPlanShape=document.getElementById("footprintPlanShape");
var THREE=window.THREE,scene=new THREE.Scene();var width=document.getElementById("width"),height=document.getElementById("height"),depth=document.getElementById("depth"),steps=document.getElementById("steps"),shape=document.getElementById("shape"),frame=document.getElementById("frame"),wood=document.getElementById("wood"),risers=document.getElementById("risers"),shoes=document.getElementById("shoes"),underSpace=document.getElementById("underSpace"),railing=document.getElementById("railing"),railingSide=document.getElementById("railingSide"),handrail=document.getElementById("handrail"),balusterStyle=document.getElementById("balusterStyle"),lighting=document.getElementById("lighting"),lightingMode=document.getElementById("lightingMode"),nightView=document.getElementById("nightView"),widthValue=document.getElementById("widthValue"),heightValue=document.getElementById("heightValue"),depthValue=document.getElementById("depthValue"),stepsValue=document.getElementById("stepsValue"),riseReadout=document.getElementById("riseReadout"),stepsReadout=document.getElementById("stepsReadout"),widthReadout=document.getElementById("widthReadout"),modelDimensions=document.getElementById("modelDimensions"),summaryText=document.getElementById("summaryText"),comfortNote=document.getElementById("comfortNote"),footprintDimensions=document.getElementById("footprintDimensions"),projectedArea=document.getElementById("projectedArea"),landingDimensions=document.getElementById("landingDimensions"),underSpaceMetric=document.getElementById("underSpaceMetric"),underSpaceDimensions=document.getElementById("underSpaceDimensions");scene.background=new THREE.Color(0xf1eee8);scene.fog=new THREE.Fog(0xf1eee8,13,28);
var camera=new THREE.PerspectiveCamera(37,1,.05,100),renderer;
var compactScreen=window.matchMedia("(max-width: 720px)").matches,deviceMemory=Number(navigator.deviceMemory)||0,cores=Number(navigator.hardwareConcurrency)||0,connection=navigator.connection||navigator.mozConnection||navigator.webkitConnection,constrainedConnection=!!connection&&(connection.saveData===true||/^(slow-2g|2g|3g)$/.test(connection.effectiveType||"")),lowPowerDevice=(deviceMemory>0&&deviceMemory<=4)||(cores>0&&cores<=4)||constrainedConnection,pixelRatioLimit=compactScreen?(lowPowerDevice?1.05:1.4):(lowPowerDevice?1.25:1.75);
try{renderer=new THREE.WebGLRenderer({canvas:canvas,antialias:!lowPowerDevice,alpha:false,preserveDrawingBuffer:true});}catch(e){showCanvasFailure();return;}
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,pixelRatioLimit));renderer.shadowMap.enabled=!lowPowerDevice;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1;
var ambient=new THREE.HemisphereLight(0xfaf7ef,0x786d5d,1.35);scene.add(ambient);
var key=new THREE.DirectionalLight(0xfff4df,2.2);key.position.set(-4,8,6);key.castShadow=true;key.shadow.mapSize.set(compactScreen?512:1024,compactScreen?512:1024);key.shadow.camera.left=-8;key.shadow.camera.right=8;key.shadow.camera.top=8;key.shadow.camera.bottom=-8;key.shadow.bias=-.0004;scene.add(key);
var fill=new THREE.DirectionalLight(0xffffff,.75);fill.position.set(4,4,-5);scene.add(fill);
var ground=new THREE.Mesh(new THREE.PlaneGeometry(30,30),new THREE.MeshStandardMaterial({color:0xece8df,roughness:.95}));ground.rotation.x=-Math.PI/2;ground.position.y=-.015;ground.receiveShadow=true;scene.add(ground);
var grid=new THREE.GridHelper(20,40,0xc9c1b4,0xded9cf);grid.position.y=.002;grid.material.transparent=true;grid.material.opacity=.48;scene.add(grid);
var stairWood = window.StairWood.createMaterials({
  THREE: THREE,
  select: wood,
  lowPowerDevice: lowPowerDevice,
  compactScreen: compactScreen,
  anisotropy: Math.min(renderer.capabilities.getMaxAnisotropy(), lowPowerDevice ? 2 : 4),
  render: render
});
var woodMats = stairWood.materials, woodNames = stairWood.names;
var assemblyButton = document.getElementById("playAssembly");
var detailButton = document.getElementById("detailView");
var treadModel = null;
var motion = window.createStairMotion({
  render: renderNow,
  button: assemblyButton,
  status: document.getElementById("assemblyStatus")
});
var steel=new THREE.MeshStandardMaterial({color:0x343c37,metalness:.72,roughness:.34}),riserMats={white:new THREE.MeshStandardMaterial({color:0xf2efe8,roughness:.78}),gray:new THREE.MeshStandardMaterial({color:0x858681,roughness:.72}),stone:new THREE.MeshStandardMaterial({color:0xaaa69c,roughness:.88}),marble:new THREE.MeshStandardMaterial({color:0xe4e0d8,roughness:.28})},glassMat=new THREE.MeshPhysicalMaterial({color:0xb8d2d4,transparent:true,opacity:.23,roughness:.12,metalness:.02,depthWrite:false,side:THREE.DoubleSide}),model=null,lightingStrips=[];
var view={yaw:.72,pitch:.34,distance:7.5,fitDistance:7.5,zoom:1,target:new THREE.Vector3(0,1.3,0),drag:false,x:0,y:0};
var overview = null;
function addBox(g,a,b,c,x,y,z,mat){var m=new THREE.Mesh(new THREE.BoxGeometry(a,b,c),mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;g.add(m);return m;}

function orientTreadGrain(tread) {
  // The turning flight swaps depth and width. Keep the grain running across the tread.
  var uv = tread.geometry.attributes.uv;
  var normals = tread.geometry.attributes.normal;
  for (var index = 0; index < uv.count; index += 1) {
    if (Math.abs(normals.getY(index)) < 0.9) continue;
    uv.setXY(index, uv.getY(index), 1 - uv.getX(index));
  }
  uv.needsUpdate = true;
}

function fitTreadMesh(tread) {
  var dimensions = tread.userData.tread;
  tread.scale.set(dimensions.width / treadModel.size[0], dimensions.thickness / treadModel.size[1], dimensions.depth / treadModel.size[2]);
  tread.rotation.y = dimensions.yaw;
}

function addFlightTread(group, flight, x, y, z, thickness) {
  var material = woodMats[flight.wood];
  var alongX = Math.abs(flight.dx) > .5;
  var mesh;
  if (treadModel) {
    mesh = new THREE.Mesh(treadModel.geometry, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);
  } else {
    mesh = addBox(group, alongX ? flight.depth : flight.width, thickness,
      alongX ? flight.width : flight.depth, x, y, z, material);
    if (!alongX) orientTreadGrain(mesh);
  }
  mesh.userData.tread = {
    width: flight.width, thickness: thickness, depth: flight.depth,
    yaw: Math.atan2(-flight.dx, -flight.dz),
  };
  if (treadModel) fitTreadMesh(mesh);
}

function markAssemblyPhase(group, start, phase) {
  for (var index = start; index < group.children.length; index += 1) {
    group.children[index].userData.assemblyPhase = phase;
  }
  return group.children.length;
}
function addBeam(g,a,b,w,d,mat){var v=new THREE.Vector3(b.x-a.x,b.y-a.y,b.z-a.z),len=v.length();if(len<.001)return;var m=new THREE.Mesh(new THREE.BoxGeometry(w,len,d),mat);m.position.set((a.x+b.x)/2,(a.y+b.y)/2,(a.z+b.z)/2);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),v.normalize());m.castShadow=true;m.receiveShadow=true;g.add(m);}
function addShoePanel(g,o,side){var profile=[],topOffset=.018,fasciaHeight=.15,thickness=.05,crossX=-o.dz,crossZ=o.dx;for(var i=0;i<o.count;i++){var topY=(o.base+i+1)*o.rise-topOffset;if(i===0)profile.push([0,topY]);profile.push([(i+1)*o.depth,topY]);if(i<o.count-1)profile.push([(i+1)*o.depth,(o.base+i+2)*o.rise-topOffset]);}var shape=new THREE.Shape();shape.moveTo(profile[0][0],profile[0][1]);for(var p=1;p<profile.length;p++)shape.lineTo(profile[p][0],profile[p][1]);for(var q=profile.length-1;q>=0;q--)shape.lineTo(profile[q][0],profile[q][1]-fasciaHeight);shape.closePath();var geometry=new THREE.ExtrudeGeometry(shape,{depth:thickness,bevelEnabled:false,steps:1});geometry.translate(0,0,-thickness/2);var edge=side*(o.width/2+.003),panel=new THREE.Mesh(geometry,woodMats[o.wood]);panel.position.set(o.x+crossX*edge,0,o.z+crossZ*edge);panel.rotation.y=Math.atan2(-o.dz,o.dx);panel.castShadow=true;panel.receiveShadow=true;g.add(panel);}
function addGlassPanel(g,o,side,startStep,stepCount){var fullRun=stepCount*o.depth,panelGap=.012,run=Math.max(.04,fullRun-panelGap*2),startInset=Math.min(panelGap,fullRun*.2),lowStart=(o.base+startStep)*o.rise+.08+(startInset/o.depth)*o.rise,lowEnd=(o.base+startStep+stepCount)*o.rise+.08-(startInset/o.depth)*o.rise,panelHeight=.88,crossX=-o.dz,crossZ=o.dx,edge=side*(o.width*.5+.1),startX=o.x+o.dx*(startStep*o.depth+startInset),startZ=o.z+o.dz*(startStep*o.depth+startInset),shape=new THREE.Shape();shape.moveTo(0,lowStart);shape.lineTo(run,lowEnd);shape.lineTo(run,lowEnd+panelHeight);shape.lineTo(0,lowStart+panelHeight);shape.closePath();var geometry=new THREE.ExtrudeGeometry(shape,{depth:.012,bevelEnabled:false,steps:1}),panel=new THREE.Mesh(geometry,glassMat);panel.position.set(startX+crossX*edge,0,startZ+crossZ*edge);panel.rotation.y=Math.atan2(-o.dz,o.dx);panel.castShadow=false;panel.receiveShadow=false;g.add(panel);}
function addClosedStringer(g,o,side){var profile=[],plateHeight=.14,plateThickness=.065,crossX=-o.dz,crossZ=o.dx,edge=side*(o.width*.5-.025);profile.push([0,(o.base+1)*o.rise-.028]);for(var i=0;i<o.count;i++){profile.push([(i+1)*o.depth,(o.base+i+1)*o.rise-.028]);if(i<o.count-1)profile.push([(i+1)*o.depth,(o.base+i+2)*o.rise-.028]);}var shape=new THREE.Shape();shape.moveTo(profile[0][0],profile[0][1]);for(var p=1;p<profile.length;p++)shape.lineTo(profile[p][0],profile[p][1]);for(var q=profile.length-1;q>=0;q--)shape.lineTo(profile[q][0],profile[q][1]-plateHeight);shape.closePath();var geometry=new THREE.ExtrudeGeometry(shape,{depth:plateThickness,bevelEnabled:false,steps:1});geometry.translate(0,0,-plateThickness/2);var plate=new THREE.Mesh(geometry,steel);plate.position.set(o.x+crossX*edge,0,o.z+crossZ*edge);plate.rotation.y=Math.atan2(-o.dz,o.dx);plate.castShadow=true;plate.receiveShadow=true;g.add(plate);}
function addUnderStairStorage(g,o,mode){
  if(!mode||mode==="none")return;
  // Keep the enclosure tucked just below the actual underside of the stair
  // boards at both ends. The old start/end offsets left a visible triangular
  // opening near the first tread and a larger gap below the last one.
  var run=o.count*o.depth,underBoardClearance=.004,topStart=Math.max(.035,(o.base+1)*o.rise-.055-underBoardClearance),topEnd=Math.max(topStart+.04,(o.base+o.count)*o.rise-.055-underBoardClearance),profile=[[0,0],[run,0],[run,topEnd],[0,topStart]],shape=new THREE.Shape();
  shape.moveTo(profile[0][0],profile[0][1]);for(var p=1;p<profile.length;p++)shape.lineTo(profile[p][0],profile[p][1]);shape.closePath();
  var crossX=-o.dz,crossZ=o.dx,thickness=.024,mat=woodMats[o.wood];
  [-1,1].forEach(function(side){var geometry=new THREE.ExtrudeGeometry(shape,{depth:thickness,bevelEnabled:false,steps:1});geometry.translate(0,0,-thickness/2);var edge=side*(o.width/2-.035),panel=new THREE.Mesh(geometry,mat);panel.position.set(o.x+crossX*edge,0,o.z+crossZ*edge);panel.rotation.y=Math.atan2(-o.dz,o.dx);panel.castShadow=true;panel.receiveShadow=true;g.add(panel);});
  if(mode==="closed")return;
  // Add real inset facade panels on both visible sides. Previously only thin
  // divider/handle lines were drawn, so the selected cabinet looked like an
  // empty frame instead of doors or drawers.
  var facadeMat=woodMats[o.wood],gap=.018,facadeThickness=.012,facadeSides=[-1,1];
  facadeSides.forEach(function(side){
    var edge=side*(o.width/2-.035),faceOffset=side*(thickness/2+facadeThickness/2+.002);
    function addFacade(points){
      if(points.length<3)return;
      var panelShape=new THREE.Shape();panelShape.moveTo(points[0][0],points[0][1]);
      for(var i=1;i<points.length;i++)panelShape.lineTo(points[i][0],points[i][1]);
      panelShape.closePath();
      var geometry=new THREE.ExtrudeGeometry(panelShape,{depth:facadeThickness,bevelEnabled:false,steps:1});
      geometry.translate(0,0,-facadeThickness/2);
      var panel=new THREE.Mesh(geometry,facadeMat);
      panel.position.set(o.x+crossX*edge+crossX*faceOffset,0,o.z+crossZ*edge+crossZ*faceOffset);
      panel.rotation.y=Math.atan2(-o.dz,o.dx);panel.castShadow=true;panel.receiveShadow=true;g.add(panel);
    }
    function roofAt(u){return topStart+(topEnd-topStart)*(u/run);}
    if(mode==="doors"){
      var cuts=[0,run/3,run*2/3,run];
      for(var door=0;door<3;door++){
        var x0=cuts[door]+(door?gap/2:0),x1=cuts[door+1]-(door<2?gap/2:0);
        var y0=Math.max(.055,roofAt(x0)-gap),y1=Math.max(.055,roofAt(x1)-gap);
        if(y1>.08){
          addFacade([[x0,.025],[x1,.025],[x1,y1],[x0,y0]]);
          var pullRun=x1-.045,pullY=(y0+y1)/2,pullCross=edge+faceOffset+side*.012;
          addBeam(g,
            {x:o.x+o.dx*pullRun+crossX*pullCross,y:pullY-.045,z:o.z+o.dz*pullRun+crossZ*pullCross},
            {x:o.x+o.dx*pullRun+crossX*pullCross,y:pullY+.045,z:o.z+o.dz*pullRun+crossZ*pullCross},
            .014,.014,steel);
        }
      }
    }else{
      // Divide drawers into bays. The top drawer in each bay follows the stair
      // slope, keeping the facade below the flight instead of cutting through it.
      var drawerGap=.018,bayCuts=[0,run/3,run*2/3,run];
      for(var bay=0;bay<3;bay++){
        var left=bayCuts[bay]+(bay?drawerGap/2:0),right=bayCuts[bay+1]-(bay<2?drawerGap/2:0);
        var roofLeft=roofAt(left)-.035,roofRight=roofAt(right)-.035;
        var usableHeight=Math.min(roofLeft,roofRight)-.025;
        if(right-left<.12||usableHeight<.16)continue;
        var drawerRows=Math.max(1,Math.min(5,Math.floor((usableHeight+drawerGap)/.38)));
        var drawerHeight=(usableHeight-(drawerRows-1)*drawerGap)/drawerRows;
        for(var row=0;row<drawerRows;row++){
          var bottom=.025+row*(drawerHeight+drawerGap),isTop=row===drawerRows-1;
          var topLeft=isTop?roofLeft:bottom+drawerHeight,topRight=isTop?roofRight:bottom+drawerHeight;
          if(Math.min(topLeft,topRight)-bottom<.11)continue;
          addFacade([[left,bottom],[right,bottom],[right,topRight],[left,topLeft]]);
          var handleX=(left+right)/2,handleY=bottom+(Math.min(topLeft,topRight)-bottom)*.55;
          addBeam(g,
            {x:o.x+o.dx*(handleX-.035)+crossX*(edge+faceOffset+side*.009),y:handleY,z:o.z+o.dz*(handleX-.035)+crossZ*(edge+faceOffset+side*.009)},
            {x:o.x+o.dx*(handleX+.035)+crossX*(edge+faceOffset+side*.009),y:handleY,z:o.z+o.dz*(handleX+.035)+crossZ*(edge+faceOffset+side*.009)},
            .012,.012,steel);
        }
      }
    }
  });
}
function addRoundBaluster(g,x,y,z,height,mat){var mesh=new THREE.Mesh(new THREE.CylinderGeometry(.018,.018,height,12),mat);mesh.position.set(x,y+height/2,z);mesh.castShadow=true;mesh.receiveShadow=true;g.add(mesh);}
function addClassicBaluster(g,x,y,z,height,mat){var profile=[[.025,0],[.025,.08],[.041,.13],[.03,.19],[.026,.48],[.038,.55],[.028,.64],[.041,.7],[.025,.75],[.025,.84]],points=profile.map(function(p){return new THREE.Vector2(p[0],p[1]*(height/.84));}),mesh=new THREE.Mesh(new THREE.LatheGeometry(points,12),mat);mesh.position.set(x,y,z);mesh.castShadow=true;mesh.receiveShadow=true;g.add(mesh);}

function addOpenStringers(group, flight, board) {
  var mono = flight.frame === "mono";
  var offsets = mono ? [0] : [-flight.width * .42, flight.width * .42];
  var profile = mono ? .105 : .075;
  var slope = flight.rise / flight.depth;
  var clearance = .012;
  var beamDrop = board + clearance + profile / 2 * Math.hypot(1, slope);
  var alongX = Math.abs(flight.dx) > .5;
  var run = flight.count * flight.depth;
  var plateWidth = mono ? profile * 1.55 : Math.min(profile * 1.55, flight.width * .15);
  var brackets = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), steel, offsets.length * flight.count * 2);
  var piece = new THREE.Object3D();
  var pieceIndex = 0;

  function addSupportPiece(x, y, z, depth, height, width) {
    piece.position.set(x, y, z);
    piece.scale.set(alongX ? depth : width, height, alongX ? width : depth);
    piece.updateMatrix();
    brackets.setMatrixAt(pieceIndex++, piece.matrix);
  }

  offsets.forEach(function (offset) {
    var x = flight.x - flight.dz * offset;
    var z = flight.z + flight.dx * offset;
    var y = flight.base * flight.rise - beamDrop;
    addBeam(group, { x: x, y: y, z: z },
      { x: x + flight.dx * run, y: y + flight.count * flight.rise, z: z + flight.dz * run }, profile, profile, steel);

    for (var index = 0; index < flight.count; index += 1) {
      var stepCenter = (index + .5) * flight.depth;
      var top = (flight.base + index + 1) * flight.rise - board;
      var beamTop = top - flight.rise / 2 - clearance;
      var bottom = beamTop - slope * .025 - .01;
      var sx = x + flight.dx * stepCenter;
      var sz = z + flight.dz * stepCenter;
      addSupportPiece(sx, (top + bottom) / 2, sz, .05, top - bottom, profile * .72);
      addSupportPiece(sx, top - .006, sz, .105, .012, plateWidth);
    }
  });
  brackets.instanceMatrix.needsUpdate = true;
  brackets.castShadow = true;
  brackets.receiveShadow = true;
  group.add(brackets);
}

function clearModel(){if(model){model.traverse(function(o){if(o.isInstancedMesh)o.dispose();if(o.geometry&&o.geometry!==treadModel?.geometry)o.geometry.dispose();if(o.material&&o.material.userData&&o.material.userData.disposeOnRebuild)o.material.dispose();});scene.remove(model);}}
function flight(g,o){
  var crossX=-o.dz,crossZ=o.dx,board=.055,alongX=Math.abs(o.dx)>.5;
  var partStart = g.children.length;
  for(var i=0;i<o.count;i++){
    var d=(i+.5)*o.depth,x=o.x+o.dx*d,z=o.z+o.dz*d,y=(o.base+i+1)*o.rise-board/2;
    // At a turn the landing already covers the top tread at the same elevation.
    if (!o.endsAtLanding || i < o.count - 1) addFlightTread(g, o, x, y, z, board);
    if(o.risers!=="none"){
      // Extend the riser into both neighboring treads. This closes the visible
      // seams while keeping its front face flush with the front edge of the tread.
      var riserOverlap=.006,riserHeight=Math.max(.08,o.rise-board+2*riserOverlap),riserY=(o.base+i+.5)*o.rise-board/2;
      // Place the riser at the lower/front edge of its tread. The previous
      // position used the upper/back edge, so risers appeared one tread too far
      // forward when viewed from below. Its board-thick footprint overlaps the
      // tread above and the tread below to keep the closed face continuous.
      // Give the riser a small hidden overlap into the lower tread along the
      // walking direction as well. Vertical overlap alone left a coplanar seam
      // at the tread edge, which could read as a thin gap in the 3D preview.
      var riserDepth=board+riserOverlap,riserWidth=o.width+.006,riserX=x-o.dx*(o.depth/2-board/2)-o.dx*riserOverlap/2,riserZ=z-o.dz*(o.depth/2-board/2)-o.dz*riserOverlap/2;
      addBox(g,alongX?riserDepth:riserWidth,riserHeight,alongX?riserWidth:riserDepth,riserX,riserY,riserZ,riserMats[o.risers]);
    }
  }
  partStart = markAssemblyPhase(g, partStart, 1);
  if(o.shoes!=="none"){
    // One continuous wood fascia per selected side avoids visible seams between treads.
    // The side vector is the right-hand side when looking up the flight.
    // Use -1 for the visitor's left and +1 for the visitor's right.
    var shoeSides=o.shoes==="both"?[-1,1]:[o.shoes==="left"?-1:1];
    shoeSides.forEach(function(side){addShoePanel(g,o,side);});
  }
  partStart = markAssemblyPhase(g, partStart, 2);
  if(o.frame==="closed")[-1,1].forEach(function(side){addClosedStringer(g,o,side);});
  else addOpenStringers(g, o, board);
  partStart = markAssemblyPhase(g, partStart, 0);
  if(o.railing!=="none"){
    var railingSides=o.railingSide==="both"?[-1,1]:[o.railingSide==="right"?1:-1];
    railingSides.forEach(function(side){
      var edge=side*(o.width*.5+.1);
      if(o.railing==="glass"){
        // Separate the long glass wall into manageable panels with slim steel joints.
        var panelSteps=3;
        for(var p=0;p<o.count;p+=panelSteps){
          var panelCount=Math.min(panelSteps,o.count-p),panelStartY=(o.base+p)*o.rise+.08,panelEndY=(o.base+p+panelCount)*o.rise+.08;
          addGlassPanel(g,o,side,p,panelCount);
          var postX=o.x+o.dx*p*o.depth+crossX*edge,postZ=o.z+o.dz*p*o.depth+crossZ*edge;
          addBeam(g,{x:postX,y:panelStartY,z:postZ},{x:postX,y:panelStartY+.88,z:postZ},.018,.018,steel);
          if(p+panelCount===o.count){var endX=o.x+o.dx*(p+panelCount)*o.depth+crossX*edge,endZ=o.z+o.dz*(p+panelCount)*o.depth+crossZ*edge;addBeam(g,{x:endX,y:panelEndY,z:endZ},{x:endX,y:panelEndY+.88,z:endZ},.018,.018,steel);}
        }
        if(o.handrail!=="none"){
          var gsx=o.x+crossX*edge,gsz=o.z+crossZ*edge,gex=o.x+o.dx*o.count*o.depth+crossX*edge,gez=o.z+o.dz*o.count*o.depth+crossZ*edge,gsy=o.base*o.rise+.96,gey=(o.base+o.count)*o.rise+.96,glassRailMat=o.handrail==="wood"?woodMats[o.wood]:steel,glassRailSize=o.handrail==="wood"?.052:.042;
          addBeam(g,{x:gsx,y:gsy,z:gsz},{x:gex,y:gey,z:gez},glassRailSize,glassRailSize,glassRailMat);
        }
      }else{
        var balusterCount=o.count*2,balusterMat=o.balusterStyle==="classic"?woodMats[o.wood]:steel;
        for(var j=0;j<=balusterCount;j++){
          var stairPosition=j/2,px=o.x+o.dx*stairPosition*o.depth+crossX*edge,pz=o.z+o.dz*stairPosition*o.depth+crossZ*edge,py=(o.base+stairPosition)*o.rise+.06,balusterHeight=.84;
          if(o.balusterStyle==="round")addRoundBaluster(g,px,py,pz,balusterHeight,balusterMat);
          else if(o.balusterStyle==="classic")addClassicBaluster(g,px,py,pz,balusterHeight,balusterMat);
          else addBox(g,.035,balusterHeight,.035,px,py+balusterHeight/2,pz,balusterMat);
        }
        if(o.handrail!=="none"){
          var sx=o.x+crossX*edge,sz=o.z+crossZ*edge,ex=o.x+o.dx*o.count*o.depth+crossX*edge,ez=o.z+o.dz*o.count*o.depth+crossZ*edge,sy=o.base*o.rise+.88,ey=(o.base+o.count)*o.rise+.88,railMat=o.handrail==="wood"?woodMats[o.wood]:steel,railSize=o.handrail==="wood"?.055:.045;
          addBeam(g,{x:sx,y:sy,z:sz},{x:ex,y:ey,z:ez},railSize,railSize,railMat);
        }
      }
    });
  }
  partStart = markAssemblyPhase(g, partStart, 3);
  if(o.lighting){
    for(var li=0;li<o.count;li++){
      var lx=o.x+o.dx*(li+.5)*o.depth,lz=o.z+o.dz*(li+.5)*o.depth;
var ledMaterial=new THREE.MeshStandardMaterial({color:0xffdca0,emissive:0xff9838,emissiveIntensity:1.7,roughness:.28});ledMaterial.userData.disposeOnRebuild=true;
      // LEDs run across the tread, perpendicular to the direction of travel.
      var ledGeometry=alongX?new THREE.BoxGeometry(.022,.012,o.width*.76):new THREE.BoxGeometry(o.width*.76,.012,.022);
      var ledStrip=new THREE.Mesh(ledGeometry,ledMaterial);ledStrip.position.set(lx,(o.base+li+1)*o.rise-.065,lz);ledStrip.castShadow=false;g.add(ledStrip);lightingStrips.push(ledStrip);
      ledStrip.userData.assemblyPhase = 4;
    }
  }
}
function landing(g,x,z,y,sx,sz,wood){var board=addBox(g,sx,.065,sz,x,y-.0325,z,woodMats[wood]);board.userData.assemblyPhase=1;var start=g.children.length,yy=y-.13;addBeam(g,{x:x-sx*.43,y:yy,z:z-sz*.43},{x:x+sx*.43,y:yy,z:z-sz*.43},.065,.065,steel);addBeam(g,{x:x-sx*.43,y:yy,z:z+sz*.43},{x:x+sx*.43,y:yy,z:z+sz*.43},.065,.065,steel);markAssemblyPhase(g,start,0);}
var renderFrame=0;function render(){if(renderFrame)return;renderFrame=window.requestAnimationFrame(function(){renderFrame=0;renderer.render(scene,camera);});}function renderNow(){if(renderFrame){window.cancelAnimationFrame(renderFrame);renderFrame=0;}renderer.render(scene,camera);}function updateCamera(){var h=view.distance*Math.cos(view.pitch);camera.position.set(view.target.x+h*Math.sin(view.yaw),view.target.y+view.distance*Math.sin(view.pitch),view.target.z+h*Math.cos(view.yaw));camera.lookAt(view.target);}
function zoomDistance(distance) {
  return THREE.MathUtils.clamp(distance, overview ? .8 : 3.2, 22);
}

function fitView() {
  if (!model) return;
  var bounds = new THREE.Box3();
  if (overview) {
    model.children.filter(function (part) { return part.userData.tread; }).slice(0, 2)
      .forEach(function (tread) { bounds.expandByObject(tread); });
  }
  if (bounds.isEmpty()) bounds.setFromObject(model);
  if (bounds.isEmpty()) return;
  var sphere = bounds.getBoundingSphere(new THREE.Sphere());
  var tanY = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  var tanX = tanY * Math.max(camera.aspect, .7);
  var fit = sphere.radius / Math.sin(Math.atan(Math.min(tanX, tanY)));
  view.target.copy(sphere.center);
  view.fitDistance = Math.max(overview ? .9 : 4.2, fit * (camera.aspect < .85 ? 1.38 : 1.2));
  view.distance = zoomDistance(view.fitDistance * view.zoom);
  updateCamera();
}

function setDetailView(shown) {
  if (shown) {
    overview = { yaw: view.yaw, pitch: view.pitch, zoom: view.zoom };
    view.yaw = -1.05;
    view.pitch = .62;
    view.zoom = 1;
  } else {
    Object.assign(view, overview);
    overview = null;
  }
  detailButton.setAttribute("aria-pressed", String(shown));
  fitView();
  render();
}

function changeZoom(factor) {
  view.distance = zoomDistance(view.distance * factor);
  view.zoom = view.distance / view.fitDistance;
  updateCamera();
  render();
}
function updateSummary(){var w=+width.value,h=+height.value,d=+depth.value,n=+steps.value,r=Math.round(h/n),names={straight:"Прямая лестница",l:"Г-образная лестница",u:"П-образная лестница"},frames={"open-double":"открытый каркас · два боковых косоура",mono:"открытый каркас · центральный косоур",closed:"закрытый каркас"},riserNames={none:"без подступенников",white:"белые подступенники",gray:"серые подступенники",stone:"светлый камень",marble:"белый мрамор"},shoeNames={none:"без боковой обшивки",left:"боковая обшивка слева при подъёме",right:"боковая обшивка справа при подъёме",both:"боковая обшивка с двух сторон"};widthValue.textContent=w+" мм";heightValue.textContent=h+" мм";depthValue.textContent=d+" мм";stepsValue.textContent=n;riseReadout.textContent=r+" мм";stepsReadout.textContent=n;widthReadout.textContent=w+" мм";modelDimensions.textContent=w+" × "+h+" мм";summaryText.textContent=names[shape.value]+" · "+woodNames[wood.value]+" · "+frames[frame.value]+" · "+riserNames[risers.value]+" · "+shoeNames[shoes.value]+" · "+({none:"без ограждения",glass:"стеклянное ограждение",balusters:"балясины"}[railing.value])+" · "+(lighting.checked?"подсветка · "+(lightingMode.value==="smart"?"умный режим":"стандартный режим")+(nightView.checked?" · ночной вид":""):"без подсветки");comfortNote.textContent=r>220?"Подъём получается высоким. Проверьте число ступеней и высоту с инженером мастерской.":r<150?"Подъём получается низким. Проверьте удобство шага и проём с инженером мастерской.":d<250?"Глубина проступи небольшая. Итоговую эргономику проверит инженер на замере.":"Предварительная визуализация помогает сравнить варианты и не заменяет инженерный проект и замер.";}
var updateSummaryBase=updateSummary;
function updateSpaceReadouts(){
  var w=+width.value/1000,d=+depth.value/1000,n=+steps.value;
  var first=Math.ceil(n/2),last=n-first,gap=.18,spanX=n*d,spanZ=w,landingX=0,landingZ=0;
  if(shape.value==="l"){
    spanX=first*d+w/2;
    spanZ=last*d+w;
    landingX=w;landingZ=w;
  }else if(shape.value==="u"){
    spanX=first*d+w/2;
    spanZ=2*w+gap;
    landingX=w;landingZ=2*w+gap;
  }
  var envelopeArea=spanX*spanZ;
  footprintDimensions.textContent=Math.round(spanX*1000)+" × "+Math.round(spanZ*1000)+" мм";
  projectedArea.textContent=envelopeArea.toLocaleString("ru-RU",{minimumFractionDigits:2,maximumFractionDigits:2})+" м²";
  landingDimensions.textContent=landingX?Math.round(landingX*1000)+" × "+Math.round(landingZ*1000)+" мм":"Без площадки";
  if(underSpaceMetric&&underSpaceDimensions){
    var hasUnderSpace=underSpace&&underSpace.value!=="none";
    underSpaceMetric.hidden=!hasUnderSpace;
    if(hasUnderSpace){
      var storageSteps=shape.value==="straight"?n:first;
      var storageRun=storageSteps*d;
      var firstRise=(+height.value/1000)/n;
      var maxStorageHeight=Math.max(Math.max(.035,firstRise-.059)+.04,storageSteps*firstRise-.059);
      underSpaceDimensions.textContent=Math.round(storageRun*1000)+" × "+Math.round(w*1000)+" мм · до "+Math.round(maxStorageHeight*1000)+" мм";
    }
  }
  drawFootprintPlan(w,d,n,first,last,gap);
}
function drawFootprintPlan(w,d,n,first,last,gap){
  if(!footprintPlanShape)return;
  var parts=[],tx=first*d,side=(w+gap)/2;
  function add(x,z,sx,sz,cls){parts.push({x:x,z:z,sx:sx,sz:sz,cls:cls||"footprint-plan__tread"});}
  if(shape.value==="straight"){
    for(var i=0;i<n;i++)add(i*d,-w/2,d,w);
  }else if(shape.value==="l"){
    for(var a=0;a<first;a++)add(a*d,-w/2,d,w);
    add(tx-w/2,-w/2,w,w,"footprint-plan__landing");
    for(var b=0;b<last;b++)add(tx-w/2,w/2+b*d,w,d);
  }else{
    for(var c=0;c<first;c++)add(c*d,-side-w/2,d,w);
    add(tx-w/2,-(w+gap/2),w,2*w+gap,"footprint-plan__landing");
    for(var e=0;e<last;e++)add(tx-(e+1)*d,side-w/2,d,w);
  }
  var minX=Infinity,minZ=Infinity,maxX=-Infinity,maxZ=-Infinity;
  parts.forEach(function(p){minX=Math.min(minX,p.x);minZ=Math.min(minZ,p.z);maxX=Math.max(maxX,p.x+p.sx);maxZ=Math.max(maxZ,p.z+p.sz);});
  var worldW=Math.max(maxX-minX,.01),worldZ=Math.max(maxZ-minZ,.01),scale=Math.min(208/worldW,108/worldZ),offsetX=(240-worldW*scale)/2,offsetY=(140-worldZ*scale)/2;
  footprintPlanShape.replaceChildren();
  parts.forEach(function(p){
    var rect=document.createElementNS("http://www.w3.org/2000/svg","rect");
    rect.setAttribute("class",p.cls);
    rect.setAttribute("x",(offsetX+(p.x-minX)*scale).toFixed(2));
    rect.setAttribute("y",(offsetY+(p.z-minZ)*scale).toFixed(2));
    rect.setAttribute("width",Math.max(1,p.sx*scale).toFixed(2));
    rect.setAttribute("height",Math.max(1,p.sz*scale).toFixed(2));
    rect.setAttribute("rx","1.2");
    footprintPlanShape.appendChild(rect);
  });
  var dimensionGroup=document.getElementById("footprintPlanDimensions");
  if(!dimensionGroup)return;
  dimensionGroup.replaceChildren();
  var NS="http://www.w3.org/2000/svg";
  function addDimension(x1,y1,x2,y2,label,tx,ty,rotation){
    var line=document.createElementNS(NS,"line");
    line.setAttribute("class","footprint-plan__dimension");
    line.setAttribute("x1",x1);line.setAttribute("y1",y1);line.setAttribute("x2",x2);line.setAttribute("y2",y2);
    dimensionGroup.appendChild(line);
    var text=document.createElementNS(NS,"text");
    text.setAttribute("class","footprint-plan__dimension-label");
    text.setAttribute("text-anchor","middle");text.setAttribute("x",tx);text.setAttribute("y",ty);
    if(rotation)text.setAttribute("transform","rotate("+rotation+" "+tx+" "+ty+")");
    text.textContent=label;dimensionGroup.appendChild(text);
  }
  var planRight=offsetX+worldW*scale,planBottom=offsetY+worldZ*scale;
  var widthLabel=Math.round(worldW*1000).toLocaleString("ru-RU").replace(/\u00a0/g," ")+" мм";
  var depthLabel=Math.round(worldZ*1000).toLocaleString("ru-RU").replace(/\u00a0/g," ")+" мм";
  addDimension(offsetX,130,planRight,130,widthLabel,(offsetX+planRight)/2,127,0);
  addDimension(230,offsetY,230,planBottom,depthLabel,235,(offsetY+planBottom)/2,90);
}
function updateLightingPreview() {
  document.querySelectorAll(".lighting-option").forEach(function (element) {
    element.classList.toggle("is-visible", lighting.checked);
  });
  var dark = lighting.checked && nightView.checked;
  scene.background.set(dark ? 0x111712 : 0xf1eee8);
  scene.fog.color.set(dark ? 0x111712 : 0xf1eee8);
  ambient.intensity = dark ? 0.24 : 1.35;
  key.intensity = dark ? 0.42 : 2.2;
  fill.intensity = dark ? 0.12 : 0.75;
  ground.material.color.set(dark ? 0x1b211c : 0xece8df);
  grid.material.opacity = dark ? 0.18 : 0.48;
  motion.setLighting(lightingStrips, lighting.checked ? lightingMode.value : "off");
  render();
}

if ("IntersectionObserver" in window) {
  new IntersectionObserver(function (entries) {
    motion.setVisible(entries[0].isIntersecting);
  }, { threshold: 0.01 }).observe(wrap);
} else {
  motion.setVisible(true);
}
updateSummary=function(){var hasRailing=railing.value!=="none";railingSide.closest(".field").style.display=hasRailing?"":"none";handrail.closest(".field").style.display=hasRailing?"":"none";balusterStyle.closest(".field").style.display=railing.value==="balusters"?"":"none";updateSummaryBase();updateSpaceReadouts();var storageNames={none:"пространство под лестницей открыто",closed:"закрытая обшивка под первым маршем",doors:"шкаф с фасадами под первым маршем",drawers:"выдвижные ящики под первым маршем"};summaryText.textContent+=" · "+storageNames[underSpace.value];if(underSpace.value!=="none"&&underSpaceDimensions){summaryText.textContent+=" · ориентировочный габарит эскиза под маршем "+underSpaceDimensions.textContent;}if(hasRailing){var handrailNames={wood:"деревянный поручень",metal:"металлический поручень",none:"без поручня"};summaryText.textContent+=" · "+({left:"слева при подъёме",right:"справа при подъёме",both:"с обеих сторон"}[railingSide.value]||"")+" · "+handrailNames[handrail.value];if(railing.value==="balusters"){var balusterNames={square:"квадратные стойки",round:"круглые металлические",classic:"классические деревянные балясины"};summaryText.textContent+=" · "+balusterNames[balusterStyle.value];}}};
function rebuild(){var w=+width.value/1000,h=+height.value/1000,d=+depth.value/1000,n=+steps.value,r=h/n,s=shape.value,f=frame.value,woodKey=wood.value,riserKey=risers.value,shoeKey=shoes.value;motion.stopAssembly();motion.setLighting([],"off");lightingStrips=[];clearModel();model=new THREE.Group();scene.add(model);var first=Math.ceil(n/2),last=n-first,gap=.18;
if(s==="straight")flight(model,{x:0,z:0,dx:1,dz:0,base:0,count:n,width:w,depth:d,rise:r,frame:f,wood:woodKey,risers:riserKey,shoes:shoeKey,railing:railing.value,railingSide:railingSide.value,handrail:handrail.value,balusterStyle:balusterStyle.value,lighting:lighting.checked});
else if(s==="l"){flight(model,{x:0,z:0,dx:1,dz:0,base:0,count:first,endsAtLanding:true,width:w,depth:d,rise:r,frame:f,wood:woodKey,risers:riserKey,shoes:shoeKey,railing:railing.value,railingSide:railingSide.value,handrail:handrail.value,balusterStyle:balusterStyle.value,lighting:lighting.checked});var cx=first*d;landing(model,cx,0,first*r,w,w,woodKey);flight(model,{x:cx,z:w/2,dx:0,dz:1,base:first,count:last,width:w,depth:d,rise:r,frame:f,wood:woodKey,risers:riserKey,shoes:shoeKey,railing:railing.value,railingSide:railingSide.value,handrail:handrail.value,balusterStyle:balusterStyle.value,lighting:lighting.checked});}
else{var side=(w+gap)/2;flight(model,{x:0,z:-side,dx:1,dz:0,base:0,count:first,endsAtLanding:true,width:w,depth:d,rise:r,frame:f,wood:woodKey,risers:riserKey,shoes:shoeKey,railing:railing.value,railingSide:railingSide.value,handrail:handrail.value,balusterStyle:balusterStyle.value,lighting:lighting.checked});var tx=first*d;landing(model,tx,0,first*r,w,2*w+gap,woodKey);flight(model,{x:tx,z:side,dx:-1,dz:0,base:first,count:last,width:w,depth:d,rise:r,frame:f,wood:woodKey,risers:riserKey,shoes:shoeKey,railing:railing.value,railingSide:railingSide.value,handrail:handrail.value,balusterStyle:balusterStyle.value,lighting:lighting.checked});}
if(underSpace.value!=="none"){var storageStart=model.children.length,storageCount=s==="straight"?n:first,storageZ=s==="u"?-(w+gap)/2:0;addUnderStairStorage(model,{x:0,z:storageZ,dx:1,dz:0,base:0,count:storageCount,width:w,depth:d,rise:r,wood:woodKey},underSpace.value);markAssemblyPhase(model,storageStart,2);}
 var bounds=new THREE.Box3().setFromObject(model),center=bounds.getCenter(new THREE.Vector3());model.position.x-=center.x;model.position.z-=center.z;fitView();updateSummary();updateLightingPreview();updateRequestLink();}

function updateRequestLink() {
  var count = Number(steps.value);
  var floorHeight = Number(height.value);
  var details = summaryText.textContent + " · ширина марша " + width.value
    + " мм · высота этажа " + floorHeight
    + " мм · глубина ступени " + depth.value + " мм · " + count
    + " подъёмов · подъём " + Math.round(floorHeight / count)
    + " мм · габарит в плане " + footprintDimensions.textContent
    + " · площадь по внешним габаритам " + projectedArea.textContent;
  if (landingDimensions.textContent !== "Без площадки") {
    details += " · площадка " + landingDimensions.textContent;
  }
  var url = new URL("./index.html", window.location.href);
  url.searchParams.set("stair_config", details.slice(0, 500));
  url.hash = "contact";
  document.getElementById("submitLink").href = url.href;
}

function resize(){var rect=wrap.getBoundingClientRect();if(rect.width<1||rect.height<1)return;renderer.setSize(rect.width,rect.height,false);camera.aspect=rect.width/rect.height;camera.updateProjectionMatrix();fitView();render();}
var rangeRebuildTimer=0;
function scheduleRangeRebuild(){updateSummary();updateRequestLink();if(rangeRebuildTimer)return;rangeRebuildTimer=window.setTimeout(function(){rangeRebuildTimer=0;rebuild();},lowPowerDevice?170:100);}
function flushRangeRebuild(){if(rangeRebuildTimer){window.clearTimeout(rangeRebuildTimer);rangeRebuildTimer=0;}rebuild();}
["shape","frame","wood","risers","shoes","underSpace","railing","railingSide","handrail","balusterStyle","lighting"].forEach(function(id){document.getElementById(id).addEventListener("change",rebuild);});
wood.addEventListener("change",function(){stairWood.load(wood.value);});
[lightingMode, nightView].forEach(function (control) {
  control.addEventListener("change", function () {
    updateLightingPreview();
    updateSummary();
    updateRequestLink();
  });
});
function bringViewIntoSight() {
  var viewBounds = wrap.getBoundingClientRect();
  if (viewBounds.bottom <= 0 || viewBounds.top >= window.innerHeight) {
    wrap.scrollIntoView({ block: "nearest" });
  }
}
assemblyButton.addEventListener("click", function () {
  bringViewIntoSight();
  if (overview) setDetailView(false);
  motion.toggle(model);
});
detailButton.addEventListener("click", function () {
  bringViewIntoSight();
  motion.stopAssembly();
  setDetailView(!overview);
});
[width,height,depth,steps].forEach(function(input){input.addEventListener("input",scheduleRangeRebuild);input.addEventListener("change",flushRangeRebuild);});
var pointers=new Map();
canvas.addEventListener("pointerdown",function(e){if(e.pointerType==="mouse"&&e.button!==0)return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.setPointerCapture(e.pointerId);if(pointers.size===1){view.drag=true;view.x=e.clientX;view.y=e.clientY;canvas.style.cursor="grabbing";}else{view.drag=false;var ps=Array.from(pointers.values());view.pinchDistance=Math.hypot(ps[0].x-ps[1].x,ps[0].y-ps[1].y);}});
canvas.addEventListener("pointermove",function(e){if(!pointers.has(e.pointerId))return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size>=2){var ps=Array.from(pointers.values()),dist=Math.hypot(ps[0].x-ps[1].x,ps[0].y-ps[1].y);if(view.pinchDistance&&dist>1)changeZoom(view.pinchDistance/dist);view.pinchDistance=dist;return;}if(!view.drag)return;var dx=e.clientX-view.x,dy=e.clientY-view.y;view.x=e.clientX;view.y=e.clientY;view.yaw-=dx*.008;view.pitch=Math.max(.12,Math.min(1.2,view.pitch+dy*.006));updateCamera();render();});
function endPointer(e){pointers.delete(e.pointerId);view.pinchDistance=null;if(pointers.size===1){var p=Array.from(pointers.values())[0];view.drag=true;view.x=p.x;view.y=p.y;}else{view.drag=false;canvas.style.cursor="grab";}}
canvas.addEventListener("pointerup",endPointer);canvas.addEventListener("pointercancel",endPointer);
canvas.addEventListener("wheel",function(e){e.preventDefault();changeZoom(Math.exp(e.deltaY*.001));},{passive:false});canvas.addEventListener("contextmenu",function(e){e.preventDefault();});
canvas.addEventListener("keydown", function (event) {
  var direction = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
  if (!direction) return;
  event.preventDefault();
  view.yaw += direction[0] * .12;
  view.pitch = THREE.MathUtils.clamp(view.pitch + direction[1] * .08, .12, 1.2);
  updateCamera();
  render();
});
document.getElementById("resetView").addEventListener("click",function(){if(overview)setDetailView(false);view.yaw=.72;view.pitch=.34;view.zoom=1;fitView();render();});
document.getElementById("zoomIn").addEventListener("click",function(){changeZoom(.82);});
document.getElementById("zoomOut").addEventListener("click",function(){changeZoom(1/.82);});
document.getElementById("saveImage").addEventListener("click",function(){renderNow();var a=document.createElement("a");a.download="eskiz-lestnicy.png";a.href=renderer.domElement.toDataURL("image/png");a.click();});
if("ResizeObserver" in window){new ResizeObserver(resize).observe(wrap);}else{window.addEventListener("resize",resize,{passive:true});}resize();stairWood.load(wood.value);rebuild();
window.StairTread?.load(THREE).then(function (asset) {
  if (!asset) return;
  treadModel = asset;
  model.children.filter(function (part) { return part.userData.tread; }).forEach(function (part) {
    part.geometry.dispose();
    part.geometry = asset.geometry;
    fitTreadMesh(part);
  });
  render();
});
canvas.tabIndex = 0;
document.getElementById("assemblyControls").hidden = false;
})();
