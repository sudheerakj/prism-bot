import { useRef, useEffect } from 'react'

export default function RichTextEditor({ value, onChange, disabled }) {
  const ref = useRef(null)

  useEffect(() => {
    if (ref.current && ref.current.innerHTML !== value) {
      ref.current.innerHTML = value || ''
    }
  }, [value])

  const exec = (cmd) => {
    ref.current.focus()
    document.execCommand(cmd, false, null)
    onChange(ref.current.innerHTML)
  }

  return (
    <div>
      <div className="rte-toolbar">
        <button type="button" title="Bold" onMouseDown={(e) => e.preventDefault()} onClick={() => exec('bold')}><b>B</b></button>
        <button type="button" title="Bullet list" onMouseDown={(e) => e.preventDefault()} onClick={() => exec('insertUnorderedList')}>•</button>
        <button type="button" title="Numbered list" onMouseDown={(e) => e.preventDefault()} onClick={() => exec('insertOrderedList')}>1.</button>
      </div>
      <div
        ref={ref}
        className="rte-content"
        contentEditable={!disabled}
        suppressContentEditableWarning
        onBlur={(e) => onChange(e.currentTarget.innerHTML)}
      />
    </div>
  )
}
