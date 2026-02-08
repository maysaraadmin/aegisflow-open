import React from 'react'

export function Button({ className, variant, children, ...props }) {
  const baseClasses = "button"
  const variantClasses = {
    primary: "button-primary",
    secondary: "button-secondary",
    default: ""
  }

  const classes = `${baseClasses} ${variantClasses[variant] || variantClasses.default} ${className || ''}`

  return (
    <button className={classes} {...props}>
      {children}
    </button>
  )
}
