# Planning rules

Regions form a tree with up to six levels. Level 1 is the top.

- The goals of a region's direct children always add up to the region's own goal.
- Children share a goal in proportion to last year's revenue. If the children that are sharing had no revenue, they share equally.
- Once a person sets a region's goal, only a person setting that same region again can change it. The children beside it that nobody has set share what is left.
- Setting a goal does not change the goal of the region's parent.
- No goal is below zero or above the parent's goal.
- A change that can't satisfy these rules raises `GoalError` and leaves everything as it was. Never bend the split to make a change fit.

The plan does not round goals. Only the report does.
