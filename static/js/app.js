function getCookie(name){const value=`; ${document.cookie}`;const parts=value.split(`; ${name}=`);if(parts.length===2)return parts.pop().split(';').shift()}
document.querySelectorAll('.signup-btn').forEach(button=>{
  button.addEventListener('click',async()=>{
    button.disabled=true;
    const response=await fetch(button.dataset.url,{method:'POST',headers:{'X-CSRFToken':getCookie('csrftoken'),'Accept':'application/json'}});
    const data=await response.json();
    alert(data.success?'Signup confirmed.':data.error);
    if(data.success)location.reload();
    button.disabled=false;
  });
});

let lastSuccessfulUpdate=Date.now();
async function pollLiveData(){
  try{
    const response=await fetch('/api/live-data/',{headers:{'Accept':'application/json'},cache:'no-store'});
    if(!response.ok)throw new Error('Disconnected');
    const data=await response.json();
    lastSuccessfulUpdate=Date.now();
    const status=document.getElementById('connectionStatus');
    if(status){status.className='connection live';status.innerHTML='<span></span><b>Connected</b>'}
    if(document.getElementById('volunteerCount'))document.getElementById('volunteerCount').textContent=data.volunteer_count;
    if(document.getElementById('availableSlots'))document.getElementById('availableSlots').textContent=data.available_slots;
    if(document.getElementById('assignedCount'))document.getElementById('assignedCount').textContent=data.assigned_count;
    const stamp=new Date(data.timestamp);
    if(document.getElementById('lastUpdated'))document.getElementById('lastUpdated').textContent='Last updated: '+stamp.toLocaleString();
  }catch(error){
    const status=document.getElementById('connectionStatus');
    if(status){status.className='connection stale';status.innerHTML='<span></span><b>Disconnected</b>'}
  }
}
setInterval(()=>{
  pollLiveData();
  if(Date.now()-lastSuccessfulUpdate>30000){
    const status=document.getElementById('connectionStatus');
    if(status){status.className='connection stale';status.innerHTML='<span></span><b>Stale connection</b>'}
  }
},5000);
