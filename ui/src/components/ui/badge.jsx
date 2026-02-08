import React from 'react'

export function Badge({ className, variant, children, ...props }) {
  const baseClasses = "badge"
  const variantClasses = {
    destructive: "badge-destructive",
    secondary: "badge-secondary",
    outline: "badge-outline",
    default: ""
  }

  const classes = `${baseClasses} ${variantClasses[variant] || variantClasses.default} ${className || ''}`

  return (
    <span className={classes} {...props}>
      {children}
    </span>
  )
}
