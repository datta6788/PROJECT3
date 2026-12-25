import { useRef, type ReactNode } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import { Button } from './button';

// Radix provides modal focus containment, Escape handling and accessible semantics.
// The component is mounted only while a page has selected an item.
export function Modal({ title, children, onClose }: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  const previousFocus = useRef(typeof document !== 'undefined' ? document.activeElement : null);
  return (
    <Dialog.Root open onOpenChange={(open) => { if (!open) onClose(); }}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal-overlay" />
        <Dialog.Content
          className="modal"
          aria-describedby={undefined}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            const element = previousFocus.current;
            if (element instanceof HTMLElement && element.isConnected) element.focus();
            else document.querySelector<HTMLElement>('main h1')?.focus();
          }}
        >
          <div className="modal-inner">
            <div className="modal-heading">
              <Dialog.Title asChild><h2>{title}</h2></Dialog.Title>
              <Dialog.Close asChild>
                <Button variant="ghost" aria-label="Close dialog"><X size={20} /></Button>
              </Dialog.Close>
            </div>
            {children}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
