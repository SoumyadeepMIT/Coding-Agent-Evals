# Goal planning rules

Regions form a tree with up to six levels. Level 1 is the top.

1. **Goals tie up.** The goals of a region's direct children always add up to the region's own goal.
2. **Last year decides the split.** Children share a goal in proportion to their revenue last year. If the children that are sharing had no revenue last year, they share equally.
3. **A goal set by a person stays.** Once someone sets a region's goal, only setting that same region again can change it. Changes elsewhere are absorbed by the regions around it that nobody has set: they share what is left, split as in rule 2.
4. **Changes never move up.** Setting a region's goal does not change its parent's goal.
5. **No region is above its parent.** Nobody can set a goal that is higher than the parent's goal, or below zero.
6. **Impossible changes are refused.** If following these rules leaves some region's children unable to add up to its goal without a goal below zero, raise `GoalError` and leave the whole plan as it was. Do not bend the split in rule 2 to make a change fit.

Goals are not rounded in the plan. Only the report rounds them.
