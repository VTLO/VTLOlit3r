// Counts lines, words and characters of the text given as input (or as arguments)
const text = input || args.join(" ");
const words = text.trim() ? text.trim().split(/\s+/).length : 0;
return `lines=${text.split("\n").length} words=${words} chars=${text.length}`;
