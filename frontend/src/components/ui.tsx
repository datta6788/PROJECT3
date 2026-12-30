import { type ReactNode } from 'react';
import { Search, ChevronDown, Inbox } from 'lucide-react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '../lib/utils';
import { dayKey } from '../domain.mjs';

export { Button } from './ui/button';
export { Modal } from './ui/dialog';

const badgeVariants = cva('badge', {
  variants: {
    tone: {
      neutral: 'badge-neutral',
      green: 'badge-green',
      amber: 'badge-amber',
      blue: 'badge-blue',
    },
  },
  defaultVariants: { tone: 'neutral' },
});

export function Badge({ children, tone }: { children: ReactNode } & VariantProps<typeof badgeVariants>) {
  return <span className={cn(badgeVariants({ tone }))}>{children}</span>;
}

export function PageHeader({title, description, action}: {title:string; description:string; action?:ReactNode}) {return <header className="page-heading"><div><h1 tabIndex={-1}>{title}</h1><p>{description}</p></div>{action}</header>;}
export function Card({children,className}:{children:ReactNode; className?:string}) {return <section className={cn('card', className)}>{children}</section>;}
export function SearchInput({value,onChange,placeholder}:{value:string;onChange:(v:string)=>void;placeholder:string}) {return <label className="search-input"><Search size={17}/><input aria-label={placeholder} placeholder={placeholder} value={value} onChange={e=>onChange(e.target.value)}/></label>;}
export function SelectField({value,onChange,options,label}:{value:string;onChange:(v:string)=>void;options:(string|{value:string;label:string})[];label:string}) {return <label className="select-wrap"><span className="sr-only">{label}</span><select value={value} onChange={e=>onChange(e.target.value)}>{options.map(o=>typeof o==='string'?<option key={o} value={o}>{o}</option>:<option key={o.value} value={o.value}>{o.label}</option>)}</select><ChevronDown size={15}/></label>;}
export function Empty({title='Nothing here yet',detail}:{title?:string;detail:string}) {return <div className="empty"><Inbox size={28}/><h3>{title}</h3><p>{detail}</p></div>;}
export const dateLabel=(value:string|Date,timeZone?:string,today=dayKey(new Date(),timeZone))=>dayKey(value,timeZone)===today?'Today':new Date(value).toLocaleDateString(undefined,{day:'numeric',month:'long',year:'numeric',timeZone});
export const timeLabel=(value:string,timeZone?:string)=>new Date(value).toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit',timeZone});
export const statusLabel=(status:string)=>status==='applied'?'Applied':status==='approved'?'Approved (not submitted)':status==='ready'?'Ready for review':'Pending input';
export const statusTone=(status:string):'green'|'blue'|'amber'=>status==='applied'?'green':status==='ready'||status==='approved'?'blue':'amber';
