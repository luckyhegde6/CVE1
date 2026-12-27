(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const fileInput=$("image-file"), operation=$("operation"), parameter=$("parameter");
  const status=$("engine-status"), apply=$("apply-operation"), reset=$("reset-image"), download=$("download-result");
  const inputCanvas=$("input-canvas"), outputCanvas=$("output-canvas"), histogramCanvas=$("histogram");
  const descriptions={
    grayscale:"Convert BGR pixels to a single-channel grayscale image.",
    hsv:"Convert BGR to HSV and display the selected hue, saturation or value channel.",
    "hist-eq":"Apply global histogram equalization to the grayscale intensity channel.",
    clahe:"Apply contrast-limited adaptive histogram equalization (CLAHE) to local tiles.",
    gaussian:"Apply Gaussian smoothing. The slider selects an odd kernel size.",
    median:"Apply median filtering. The slider selects an odd neighborhood size.",
    threshold:"Apply a binary threshold. Pixels above T become white.",
    adaptive:"Apply Gaussian adaptive thresholding with a configurable odd block size.",
    canny:"Run Canny edge detection with a linked low/high threshold pair.",
    sobel:"Compute horizontal and vertical Sobel derivatives, then combine their magnitudes."
  };
  let ready=false, source=null, result=null, filename="opencv-result.png";
  function setStatus(message,kind="info"){status.textContent=message;status.dataset.kind=kind;}
  function clearMat(mat){if(mat)mat.delete();}
  function updateParameter(){
    const op=operation.value, configs={
      grayscale:[0,255,127,false],hsv:[0,255,127,false],"hist-eq":[0,255,127,false],clahe:[1,8,2,true],
      gaussian:[1,31,5,true],median:[1,15,5,true],threshold:[0,255,127,true],adaptive:[3,51,11,true],canny:[0,255,80,true],sobel:[1,7,3,true]
    }[op];
    parameter.min=configs[0];parameter.max=configs[1];parameter.value=configs[2];parameter.disabled=!ready||!configs[3];
    $("parameter-wrap").hidden=!configs[3];$("channel-wrap").hidden=op!=="hsv";
    $("parameter-value").textContent=parameter.value;$("operation-description").textContent=descriptions[op];
  }
  function odd(value){const n=Number(value);return n%2?n:n+1;}
  function grayForHistogram(mat){
    if(mat.channels()===1)return mat.clone();
    const gray=new cv.Mat();cv.cvtColor(mat,gray,cv.COLOR_RGBA2GRAY);return gray;
  }
  function drawHistogram(mat){
    const gray=grayForHistogram(mat), bins=new Uint32Array(256);
    for(let i=0;i<gray.data.length;i++)bins[gray.data[i]]++;
    gray.delete();
    const ctx=histogramCanvas.getContext("2d"),w=histogramCanvas.width,h=histogramCanvas.height;
    ctx.clearRect(0,0,w,h);ctx.fillStyle="#071018";ctx.fillRect(0,0,w,h);
    const max=Math.max(1,...bins);ctx.strokeStyle="#75e0c1";ctx.lineWidth=2;ctx.beginPath();
    bins.forEach((count,i)=>{const x=i/255*w,y=h-(count/max)*(h-24);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.stroke();
    ctx.strokeStyle="#526575";ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(0,h-1);ctx.lineTo(w,h-1);ctx.stroke();
    const nonzero=bins.reduce((a,b)=>a+(b>0?1:0),0),total=bins.reduce((a,b)=>a+b,0);
    $("histogram-summary").textContent=`256 intensity bins · ${nonzero} occupied bins · ${total.toLocaleString()} pixels · peak bin ${bins.indexOf(max)}`;
  }
  function claheFallback(gray,clipLimit,grid){
    // Deterministic local CLAHE for OpenCV.js builds that omit cv.createCLAHE.
    const h=gray.rows,w=gray.cols,src=gray.data,step=gray.step||w;
    const tilesX=Math.max(1,Math.round(grid)),tilesY=Math.max(1,Math.round(grid));
    const tileW=Math.ceil(w/tilesX),tileH=Math.ceil(h/tilesY);
    const maps=[];
    for(let ty=0;ty<tilesY;ty++){
      for(let tx=0;tx<tilesX;tx++){
        const x0=tx*tileW,y0=ty*tileH,x1=Math.min(w,x0+tileW),y1=Math.min(h,y0+tileH);
        const hist=new Uint32Array(256);let count=0;
        for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){hist[src[y*step+x]]++;count++;}
        const limit=Math.max(1,Math.round(clipLimit*count/256));
        let excess=0;
        for(let b=0;b<256;b++){if(hist[b]>limit){excess+=hist[b]-limit;hist[b]=limit;}}
        const bonus=excess/256,cdf=new Float64Array(256);let running=0;
        for(let b=0;b<256;b++){running+=hist[b]+bonus;cdf[b]=Math.min(255,Math.round(255*running/Math.max(1,count)));}
        maps.push(cdf);
      }
    }
    const dst=new Uint8Array(h*w);
    for(let y=0;y<h;y++){
      const gy=Math.min(tilesY-1,Math.floor(y/tileH)),fy=(y-gy*tileH)/tileH;
      for(let x=0;x<w;x++){
        const gx=Math.min(tilesX-1,Math.floor(x/tileW)),fx=(x-gx*tileW)/tileW;
        const i00=gy*tilesX+gx,i10=gy*tilesX+Math.min(tilesX-1,gx+1);
        const i01=Math.min(tilesY-1,gy+1)*tilesX+gx,i11=Math.min(tilesY-1,gy+1)*tilesX+Math.min(tilesX-1,gx+1);
        const value=src[y*step+x];
        const top=maps[i00][value]*(1-fx)+maps[i10][value]*fx;
        const bottom=maps[i01][value]*(1-fx)+maps[i11][value]*fx;
        dst[y*w+x]=Math.round(top*(1-fy)+bottom*fy);
      }
    }
    const out=new cv.Mat(h,w,cv.CV_8UC1);out.data.set(dst);return out;
  }
  function process(){
    if(!ready||!source)return;
    let out=null,gray=null;
    try{
      const op=operation.value,p=Number(parameter.value);
      if(op==="grayscale"){out=new cv.Mat();cv.cvtColor(source,out,cv.COLOR_RGBA2GRAY);}
      else if(op==="hsv"){const rgb=new cv.Mat(),hsv=new cv.Mat(),channels=new cv.MatVector();cv.cvtColor(source,rgb,cv.COLOR_RGBA2RGB);cv.cvtColor(rgb,hsv,cv.COLOR_RGB2HSV);cv.split(hsv,channels);out=channels.get(Number($("hsv-channel").value));rgb.delete();hsv.delete();channels.delete();}
      else{
        gray=new cv.Mat();cv.cvtColor(source,gray,cv.COLOR_RGBA2GRAY);
        if(op==="hist-eq"){out=new cv.Mat();cv.equalizeHist(gray,out);}
        else if(op==="clahe"){
          if(typeof cv.createCLAHE==="function"){out=new cv.Mat();const clahe=cv.createCLAHE(2.0,new cv.Size(8,8));clahe.apply(gray,out);clahe.delete();}
          else{out=claheFallback(gray,2.0,8);}
        }
        else if(op==="gaussian"){out=new cv.Mat();const k=odd(p);cv.GaussianBlur(gray,out,new cv.Size(k,k),0,0,cv.BORDER_DEFAULT);}
        else if(op==="median"){out=new cv.Mat();cv.medianBlur(gray,out,odd(p));}
        else if(op==="threshold"){out=new cv.Mat();cv.threshold(gray,out,p,255,cv.THRESH_BINARY);}
        else if(op==="adaptive"){out=new cv.Mat();cv.adaptiveThreshold(gray,out,255,cv.ADAPTIVE_THRESH_GAUSSIAN_C,cv.THRESH_BINARY,odd(p),2);}
        else if(op==="canny"){out=new cv.Mat();cv.Canny(gray,out,p,Math.min(255,p+80));}
        else if(op==="sobel"){const sx=new cv.Mat(),sy=new cv.Mat(),ax=new cv.Mat(),ay=new cv.Mat();cv.Sobel(gray,sx,cv.CV_16S,1,0,odd(p));cv.Sobel(gray,sy,cv.CV_16S,0,1,odd(p));cv.convertScaleAbs(sx,ax);cv.convertScaleAbs(sy,ay);out=new cv.Mat();cv.addWeighted(ax,0.5,ay,0.5,0,out);sx.delete();sy.delete();ax.delete();ay.delete();}
      }
      if(!out)throw new Error("OpenCV did not return an output matrix.");
      outputCanvas.width=out.cols;outputCanvas.height=out.rows;cv.imshow(outputCanvas,out);
      clearMat(result);result=out;out=null;drawHistogram(result);
      $("image-metadata").textContent=`Result: ${result.cols} × ${result.rows} · ${result.channels()} channel(s) · ${result.type()} · OpenCV.js`;
      filename=`cve1-${op}.png`;download.disabled=false;setStatus(`Applied ${descriptions[op]}`,"success");
    }catch(error){setStatus(`Processing failed: ${error.message||error}`,"error");}
    finally{clearMat(out);clearMat(gray);}
  }
  function loadFile(file){
    if(!file)return;
    if(file.size>20*1024*1024){setStatus("Image files must be 20 MB or smaller.","error");return;}
    if(!file.type.startsWith("image/")){setStatus("Choose a supported image file.","error");return;}
    const url=URL.createObjectURL(file),img=new Image();
    img.onload=()=>{
      try{
        const maxDimension=2400,scale=Math.min(1,maxDimension/Math.max(img.naturalWidth,img.naturalHeight));
        inputCanvas.width=Math.round(img.naturalWidth*scale);inputCanvas.height=Math.round(img.naturalHeight*scale);
        const ctx=inputCanvas.getContext("2d",{willReadFrequently:true});ctx.drawImage(img,0,0,inputCanvas.width,inputCanvas.height);
        clearMat(source);source=cv.imread(inputCanvas);clearMat(result);result=null;
        outputCanvas.width=inputCanvas.width;outputCanvas.height=inputCanvas.height;outputCanvas.getContext("2d").drawImage(inputCanvas,0,0);
        $("image-metadata").textContent=`Input: ${source.cols} × ${source.rows} · ${source.channels()} channel(s) · resized only if either dimension exceeded 2400 px.`;
        drawHistogram(source);apply.disabled=false;reset.disabled=false;operation.disabled=false;download.disabled=true;updateParameter();
        setStatus("Image loaded. Choose an operation and apply it.","success");
      }catch(error){setStatus(`Could not decode image: ${error.message||error}`,"error");}
      finally{URL.revokeObjectURL(url);}
    };
    img.onerror=()=>{URL.revokeObjectURL(url);setStatus("The selected image could not be decoded.","error");};img.src=url;
  }
  fileInput.addEventListener("change",()=>loadFile(fileInput.files[0]));
  operation.addEventListener("change",updateParameter);
  parameter.addEventListener("input",()=>$("parameter-value").textContent=parameter.value);
  apply.addEventListener("click",process);
  $("hsv-channel").addEventListener("change",process);
  reset.addEventListener("click",()=>{if(!source)return;outputCanvas.width=inputCanvas.width;outputCanvas.height=inputCanvas.height;outputCanvas.getContext("2d").drawImage(inputCanvas,0,0);clearMat(result);result=null;drawHistogram(source);download.disabled=true;setStatus("Restored original image.","success");});
  download.addEventListener("click",()=>{if(!result)return;const a=document.createElement("a");a.href=outputCanvas.toDataURL("image/png");a.download=filename;a.click();});
  function markReady(){if(ready)return;ready=true;fileInput.disabled=false;setStatus("OpenCV.js is ready. Choose an image to begin.","success");operation.disabled=false;updateParameter();}document.addEventListener("opencv-runtime-ready",markReady,{once:true});
  let attempts=0;const wait=setInterval(()=>{attempts++;if(ready){clearInterval(wait);return;}if(typeof cv!=="undefined"&&cv.Mat){markReady();clearInterval(wait);}else if(attempts>600){clearInterval(wait);setStatus("OpenCV.js did not finish loading. Check your connection and refresh the page.","error");}},100);
  window.addEventListener("pagehide",()=>{clearMat(source);clearMat(result);});
})();