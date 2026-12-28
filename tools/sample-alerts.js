// A saved copy of the MTA alerts that were active on Mon 28 Dec 2026 at 1:54 AM. Used only where the live feed can't be reached.
{
const L=(s)=>s.split(' '),same=(rs,n,stops)=>({lines:Object.fromEntries(rs.map(r=>[r,n])),stops:stops?Object.fromEntries(rs.map(r=>[r,stops])):{}});
const a=(id,type,up,on,rest,head)=>({id,type,lead:0,up,on,...rest,head,more:'',span:''});
window.SAMPLE={at:1798440846,list:[
a('282187','Delays',1798440218,[[1798440218,0]],same(['N','Q'],26),"Uptown [N][Q] trains are delayed while we investigate why a train's brakes were activated at 34 St-Herald Sq."),
a('282188','Stops Skipped',1798440233,[[1798440233,0]],same(['4','6'],29),"Downtown [4][6] trains are running on the express track from 125 St to Grand Central-42 St while we perform track maintenance at 59 St."),
a('282185','Delays',1798440249,[[1798437435,1798441140]],same(['A','E'],26),"Downtown [A][E] trains are running with delays after we removed a train from service at 34 St-Penn Station."),
a('282189','Delays',1798440845,[[1798440845,0]],same(['2'],26),"Wakefield-241 St-bound [2] trains are delayed due to an NYPD investigation at Prospect Av."),
a('37169','Station Notice',1797550655,[[1797483600,1813992842]],same(['SI'],3,['S30']),"OMNY vending machine at Tompkinsville outside the fare control area is temporarily unavailable"),
a('36744','Planned - Part Suspended',1796142762,[[1798433100,1798452000]],same(['R'],20,L('R30 R31 R32 R33 R34 R35 R36 R39 R40 R28 R29 R27')),"No late night [R] between Whitehall St-South Ferry and 59 St, Brooklyn"),
a('36742','Planned - Reroute',1796142747,[[1798272900,1798452000]],same(['Q'],18),"In Manhattan and Brooklyn, Coney Island-bound [Q] runs via the [R] from Canal St to DeKalb Av"),
a('36741','Planned - Reroute',1796142732,[[1798433100,1798452000]],same(['N'],18,L('R23 R24 R25 R26 R27 R30 R31')),"In Manhattan and Brooklyn, Coney Island-bound [N] local runs express via the Manhattan Bridge from Canal St to 36 St and skips DeKalb Av"),
a('36740','Planned - Stops Skipped',1796142718,[[1798434900,1798452000]],same(['D'],16,L('R30 R31 R32 R33 R34 R35 R36')),"In Brooklyn, Coney Island-bound [D] local skips DeKalb Av, Union St, 4 Av-9 St, Prospect Av and 25 St"),
a('36739','Planned - Stops Skipped',1796142691,[[1798274700,1798452000]],same(['N','Q'],16,L('Q01 R22 R21 R20 R19 R18 R17')),"In Manhattan, uptown [N][Q] skip Prince St, 8 St-NYU, 23 St and 28 St"),
a('35124','Planned - Stops Skipped',1798052954,[[1793005200,1799469900]],same(['1'],16,L('112 116 117')),"Downtown [1] skips 125 St"),
a('35011','Station Notice',1798040329,[[1790166600,1813992842]],same(['SI'],3,['S22']),"[SIR] New Dorp Station - St George-bound - east end entrance is closed until further notice"),
a('31498','Planned - Stops Skipped',1797523445,[[1796590800,1821671940]],same(['7'],16,L('713 712 711')),"In Queens, Flushing-bound [7] skips 52 St and 69 St\nAll trains at Woodside-61 St board from the Manhattan-bound platform"),
a('29949','Planned - Stops Skipped',1798139089,[[1797242400,1800073800]],same(['4'],16,['409']),"In the Bronx, Woodlawn-bound [4] skips Burnside Av")
]};
}
