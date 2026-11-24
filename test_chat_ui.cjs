// Execute the real page script against an inert DOM and a simulated local API.
const vm=require('vm'),assert=require('assert'),fs=require('fs');
class Element{
 constructor(tag='div'){this.tag=tag;this.children=[];this.value='';this.textContent='';this.style={};this.attributes={};this.scrollHeight=400;this.scrollTop=300;this.clientHeight=100;this.classList={toggle(){}};}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=nodes;}
 setAttribute(k,v){this.attributes[k]=v;}
 focus(){}
 set innerHTML(_){throw Error('Packet contents must never become HTML');}
}
const nodes={},events={},requests=[];
const incoming={id:1,peer:'OK1ABC-7',direction:'in',sender:'OK1ABC-7',recipient:'OK5TVR-10',text:'<b>public</b>',at:'2026-11-24T12:00:00Z',message_id:'rx1',read:0,path:'',ack_sent:0};
const outgoing={id:1,peer:'OK1ABC-7',direction:'out',sender:'OK5TVR-10',recipient:'OK1ABC-7',text:'hello',at:'2026-11-24T11:59:00Z',message_id:'001',status:'waiting_ack',attempts:1,max_attempts:3,path:''};
const data={call:'OK5TVR-10',digi_call:'OK5TVR-3',default_target:'',default_path:'',stats:{inbox:1,outbox:1,pending:1},radio_ready:true,receive_calls:['OK5TVR-10'],receive_aliases:[],retry_seconds:45,max_attempts:3,heard_messages:[],auto_ack:false,conversations:[{callsign:'OK1ABC-7',unread:1,preview:'<b>public</b>',last:incoming.at,direction:'in'}],chat_messages:[outgoing,incoming]};
const document={hidden:false,documentElement:{lang:'cs'},getElementById:id=>nodes[id]??(nodes[id]=new Element()),createElement:tag=>new Element(tag),addEventListener:(name,fn)=>events[name]=fn};
const ctx={document,window:{OK5TVRLocale:{tr:s=>s},addEventListener:(name,fn)=>events[name]=fn},location:{search:'?admin=LOCAL'},URLSearchParams,confirm:()=>true,setInterval(){},fetch:async(url,opts)=>{
 if(!opts?.method)return {ok:true,json:async()=>JSON.parse(JSON.stringify(data))};
 const payload=JSON.parse(opts.body);requests.push(payload);
 if(payload.action==='message_thread_read')for(const m of data.chat_messages)if(m.direction==='in'&&m.peer===payload.callsign&&m.id<=payload.through_id)m.read=1;
 if(payload.action==='message_send')data.chat_messages.push({...outgoing,id:2,text:payload.text,status:'queued'});
 return {ok:true,json:async()=>({ok:true,result:{message_id:'002',recipient:payload.target}})};
}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(0,'utf8'),ctx);
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await flush();await flush();
 assert(nodes.chat_title.textContent.includes('OK1ABC-7'));
 assert.equal(nodes.items.children.length,2);
 assert(nodes.items.children[0].className.includes('outgoing'));
 assert.equal(nodes.items.children[1].children[1].textContent,'<b>public</b>');
 assert.deepEqual(requests.map(r=>r.action),['message_thread_read']);
 nodes.body.value='draft A';vm.runInContext("selectConversation('OK2DEF-9')",ctx);
 nodes.body.value='draft B';vm.runInContext("selectConversation('OK1ABC-7')",ctx);
 assert.equal(nodes.body.value,'draft A');
 vm.runInContext("selectConversation('OK2DEF-9')",ctx);assert.equal(nodes.body.value,'draft B');
 vm.runInContext("selectConversation('OK1ABC-7')",ctx);
 nodes.body.value='Ahoj světe';await nodes.send.onclick();assert.equal(requests.filter(r=>r.action==='message_send').length,0);
 nodes.body.value='New text';await nodes.send.onclick();await flush();
 assert.equal(requests.filter(r=>r.action==='message_send').length,1);
 assert.equal(nodes.body.value,'');assert.equal(nodes.items.children.length,3);
 assert(requests.every(r=>!['messages_save','message_ack','message_rej'].includes(r.action)));
 document.documentElement.lang='en';events['ok5tvr:language']();
 console.log('Chat rendering, local read, escaping, drafts, ASCII and send: PASS');
})().catch(error=>{console.error(error);process.exitCode=1;});
