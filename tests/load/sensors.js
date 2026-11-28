import http from 'k6/http';
import {check,sleep} from 'k6';
const sources=Number(__ENV.SOURCES||1000);
export const options={vus:Math.min(sources,100),duration:__ENV.DURATION||'60s',thresholds:{http_req_failed:['rate<0.01'],http_req_duration:['p(95)<1000']}};
export default function(){
 const base=__ENV.BASE_URL||'http://127.0.0.1:8000';
 const events=Array.from({length:Math.min(sources,1000)},(_,i)=>({version:1,event_id:`load-${__VU}-${__ITER}-${i}`,sensor_id:`S${String(i%12).padStart(3,'0')}`,timestamp:Math.floor(Date.now()/1000),volume:50,speed:35,pm25:20,synthetic:true}));
 const r=http.post(base+'/api/events',JSON.stringify(events),{headers:{'Content-Type':'application/json','Cookie':`nc_session=${__ENV.SESSION}`,'x-csrf-token':__ENV.CSRF}});check(r,{'accepted':r.status===200});sleep(1);
}
