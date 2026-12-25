import { forwardRef, type ComponentPropsWithoutRef } from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '../../lib/utils';

export const buttonVariants = cva('button', {
  variants: {
    variant: {
      primary: 'button-primary',
      secondary: 'button-secondary',
      ghost: 'button-ghost',
      danger: 'button-danger',
    },
  },
  defaultVariants: { variant: 'primary' },
});

type ButtonProps = ComponentPropsWithoutRef<'button'> &
  VariantProps<typeof buttonVariants> & { asChild?: boolean };

// Local shadcn-style component with WYJ's existing visual tokens.
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ asChild = false, variant, className, type, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button';
    return (
      <Comp
        {...props}
        {...(!asChild ? { type: type ?? 'button' } : {})}
        className={cn(buttonVariants({ variant }), className)}
        ref={ref}
      />
    );
  },
);
Button.displayName = 'Button';
