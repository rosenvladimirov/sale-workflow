# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.


from odoo import fields, models, api, tools, _

import logging
_logger = logging.getLogger(__name__)


class ProductSetLine(models.Model):
    _inherit = 'product.set.line'

    expand_line = fields.Boolean("Split by Q-ty")
