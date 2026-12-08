/** Original monochrome illustrations, drawn in a shared landscape coordinate system. */
export function HeroArt({ slide }: { slide: number }) {
  return <svg viewBox="0 0 600 300" aria-hidden="true" focusable="false">
    {slide === 0 && <g fill="currentColor">
      <path opacity=".35" d="M8 259q90-8 186-2t183-1q95-7 214 1-126 9-236 7t-181 1Q65 271 8 259Z"/>
      <path d="M46 249v-13l56-6v-34l54-6v-29l105-36 117 28v15l51 10v-70h-3V77h4V65h5v7h7v-7h5v7h8v-7h5v12h4v31h-3v97l71 17v17l32 6v6Z"/>
      <path d="M433 77V54h5V39l6-7 6 7v15h6v23Zm10-44V17h2v16Z"/>
      <g fill="#f6f1e9">{[165,190,215,240,265,290,315,340].map(x=><path key={x} d={`M${x} 228v-32q0-8 7-12 7 4 7 12v32Z`}/>)}
      <path d="M437 103V88q6-10 13 0v15Zm0 73v-48l7-8 7 8v48Z"/></g>
      <path opacity=".5" d="m146 161 116-43 124 33-8 4-117-29-105 37Z"/>
    </g>}
    {slide === 1 && <g stroke="currentColor" fill="none">
      {[68,95].map(r=><circle key={r} cx="310" cy="145" r={r} strokeWidth="2"/>)}
      {[0,45,90,135,180,225,270,315].map(a=><g key={a} transform={`rotate(${a} 310 145)`}><path d="M406 145h28l19-17h24" strokeWidth="3"/><circle cx="480" cy="128" r="5" fill="currentColor"/></g>)}
      <path d="M310 99v82m-34 3h68m-72-65 38-9 38 9m-75 1-17 34h34Zm75 0-17 34h34Z" strokeWidth="5" strokeLinejoin="round"/>
      <text x="310" y="284" textAnchor="middle" direction="ltr" fill="#8B6B43" stroke="none" fontSize="16" letterSpacing="4">AL-MOUSTACHAR AI</text>
    </g>}
    {slide === 2 && <g fill="currentColor">
      {[[147,84,1],[252,68,1.1],[353,129,.73],[461,90,1]].map(([x,y,k],i)=><g key={x} transform={`translate(${x} ${y}) scale(${k})`}>
        <circle cy="0" r="17"/><path d={i===1?'M-17 21q18-13 34 0l22 95H24l-4 41H8l-7-40-7 40h-14l-4-41h-17Z':'M-17 21q17-11 34 0l12 57-9 3-11-32 6 105H2l-6-67-5 67h-15l5-109-11 36-9-4Z'}/>
      </g>)}
      <g transform="translate(63 155)"><circle cx="3" cy="-4" r="13"/><path d="m-9 14 22-3 8 42h23l14 36-10 4-18-28H0Z"/><circle cx="4" cy="69" r="29" fill="none" stroke="currentColor" strokeWidth="8"/></g>
      <ellipse cx="295" cy="255" rx="255" ry="4" opacity=".4"/>
    </g>}
  </svg>;
}
